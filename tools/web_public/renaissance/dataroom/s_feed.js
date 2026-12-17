/* 07 Decision feed (reference edit, 4.5-5.0 s: "X FEED POST" - a navy wall of node cards crossed by tall braided ropes of white light with
 * pink and teal strands, a dense web of thin white lines with bright sparks riding them, the picked cards wrapped in hot-pink glowing
 * frames, one hot-pink glowing orb).
 * REAL DATA: every hair of light is one 5-minute NQ bar of the newest session (nq/dataroom.json nq5), in time order left to right (one
 * rope per stretch of the session, oldest rope on the left): hair length + brightness = that bar's volume (the busiest bars burn white),
 * teal = the bar closed up, pink = it closed down. A hair that leaves its rope and crosses to the next one = a bar that closed outside the
 * bar before it on at least the session's median range. The spark riding each hair = the same bar (size = its volume, speed = its range).
 * A rope's halo = its share of the session's volume, tinted by its up / down mix.
 * Cards = real numbers (nq/lit_regime.json, edge.json, the newest live decision per bot from trading/trades.json); the thin lines between
 * them = which card's numbers feed which (row to row), sparks run along them. The two pink-framed cards = Zlarior's setup funnel over the
 * last 20 sessions: setups seen and the stop-size rule's kills, each with a bar on one scale (seen = full); the glowing orb = trades
 * taken on that same scale (4 of 124). A missing source = its part left out and "waiting for data" in the caption.
 * Motion: sparks run down the hairs and along the lines, the ropes shimmer and sway, glints chase round the pink frames, the camera pushes in. */
const MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace';
const TONE = { '': '#c3cad8', up: '#3fe6cf', down: '#ff5ea3', acc: '#ff5ea3', gold: '#ffc247', dim: '#7b869a' };
const num = (x) => (typeof x === 'number' && Number.isFinite(x) ? x : null);
/* which card's numbers feed which (source -> target); the picked path (pink lines) runs levels / regime -> scan -> rule -> pace */
const EDGES = [
  ['feed', 'range'], ['feed', 'volume'], ['feed', 'levels'], ['feed', 'scan'], ['levels', 'scan'], ['range', 'regime'], ['regime', 'rule'],
  ['scan', 'rule'], ['rule', 'pace'], ['pace', 'edge_lit'], ['pace', 'last_lit'], ['edge_lit', 'last_lit'], ['edge_atlas', 'last_atlas'],
  ['feed', 'last_lit'], ['feed', 'last_atlas'],
];
const PATH = new Set(['levels>scan', 'regime>rule', 'scan>rule', 'rule>pace']);

export default {
  id: 'feed', kicker: 'Bot / Decision pipeline', title: 'Decision feed', accent: 'pink',
  hud(D) {
    const H = D.H, f = funnel(D), bars = sessionBars(D), name = botName(D);
    let cap;
    if (f) cap = `${name} looked at ${H.int(f.seen)} setups in the last ${f.sessions} sessions and took ${H.int(f.taken)}; the stop-size rule killed ${f.killed == null ? '—' : H.int(f.killed)} of them (${f.kp == null ? '—' : f.kp.toFixed(1) + '%'}).`;
    else cap = `${name}'s setup counts: waiting for data.`;
    cap += bars.length ? ' Each hair of light is one 5-minute bar of the newest session: brighter = more contracts, pink = it closed down.' : ' Bars: waiting for data.';
    return {
      caption: cap,
      nums: f ? [
        { v: H.int(f.seen), k: 'setups seen', tone: 'acc' },
        { v: f.kp == null ? '—' : f.kp.toFixed(1) + '%', k: 'killed', tone: 'down' },
        { v: H.int(f.taken), k: 'trades taken', tone: '' },
      ] : bars.length ? [{ v: H.int(bars.length), k: '5-min bars', tone: 'acc' }] : [],
    };
  },
  build(ctx) {
    const { THREE, H, D, lite } = ctx;
    const scene = new THREE.Scene();
    const FOV = 45, Z0 = 10, VH = 2 * Z0 * Math.tan((FOV * Math.PI) / 360);
    const camera = new THREE.PerspectiveCamera(FOV, ctx.w / ctx.h, 0.1, 100);
    camera.position.set(0, 0, Z0);
    const bars = sessionBars(D), f = funnel(D), cards = cardData(D, H, bars, f);
    const U = { uT: { value: 0 }, uRes: { value: new THREE.Vector2(ctx.w * dprOf(ctx), ctx.h * dprOf(ctx)) }, uPx: { value: dprOf(ctx) } };

    /* the one projected label: the orb's number (the framed cards carry their own numbers on their bars) */
    let lab = null;
    if (f && f.taken != null) {
      lab = ctx.label(`${H.int(f.taken)} trades taken`);
      const dot = lab.el && lab.el.querySelector('i'); if (dot) dot.style.display = 'none';   // the tag sits beside its orb: no pin dot
      lab.show(false);
    }

    let world = null, asp = 0;
    const root = new THREE.Group(); scene.add(root);
    function rebuild(w, h) {
      if (world) world.dispose();
      world = make(w, h); asp = w / h; root.add(world.group);
    }

    /* ---------------------------------------------------------------- the layout (design px of the current screen -> world units) */
    function make(w, h) {
      const group = new THREE.Group(), kill = [];
      const ppu = h / VH;
      const P = (px, py, z = 0) => { const k = (Z0 - z) / Z0; return new THREE.Vector3(((px - w / 2) / ppu) * k, ((h / 2 - py) / ppu) * k, z); };
      const S = (px, z = 0) => (px / ppu) * ((Z0 - z) / Z0);
      const port = w / h < 0.8;
      const cols = port ? 3 : 4, rows = Math.max(1, Math.ceil(cards.length / cols));
      const m = port ? 4 : Math.round(w * 0.03), gap = port ? 22 : Math.round(Math.min(56, w * 0.032));
      const cw = (w - 2 * m - (cols + 1) * gap) / cols;
      const top = port ? 120 : Math.round(h * 0.19), bot = port ? Math.min(h * 0.6, 506) : h * 0.62, rgap = port ? 30 : 36;
      const ch = Math.max(40, Math.min(cw * 0.8, (bot - top - (rows - 1) * rgap) / rows));
      const cardAt = (i) => { const c = Math.floor(i / rows), r = i % rows; return { c, r, x: m + gap + c * (cw + gap), y: top + r * (ch + rgap) }; };
      const at = (key) => cards.findIndex((o) => o.key === key);
      const rnd = H.rng(4707);

      /* background: navy-black, fine scan lines, a slow scan band, vignette (never violet) */
      {
        const z = -3, vh = VH * (Z0 - z) / Z0;
        const mat = new THREE.ShaderMaterial({
          uniforms: { uT: U.uT, uPx: U.uPx },
          vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
          fragmentShader: `uniform float uT; uniform float uPx; varying vec2 vUv;
            void main(){ vec2 q = vUv - .5; float vig = 1. - smoothstep(.25, .85, length(q * vec2(1.1, .9)));
              vec3 c = mix(vec3(.0004, .0007, .0014), vec3(.0024, .0040, .0088), vig);   /* linear (the core's output pass encodes sRGB) */
              float ln = step(mod(gl_FragCoord.y, 3. * uPx), uPx); c += vec3(.0022, .003, .0056) * ln * (.35 + .65 * vig);
              float band = exp(-pow((vUv.y - (1.15 - fract(uT * .09) * 1.3)) * 22., 2.)); c += vec3(.002, .003, .006) * band;
              gl_FragColor = vec4(c, 1.); }`,
          depthWrite: false, depthTest: false,
        });
        const bg = new THREE.Mesh(new THREE.PlaneGeometry(vh * 3, vh * 1.25), mat); bg.position.z = z; bg.renderOrder = -100;
        group.add(bg); kill.push(mat, bg.geometry);
      }

      /* the cards (node wall), revealed top-down like data arriving: the navy panel lies UNDER the ropes, its words and numbers OVER them
       * (each on a soft dark plate), so the brighter web never washes a number out */
      const cardItems = [];
      {
        const z = -0.4, dpr = U.uPx.value, sc = Math.max(0.9, Math.min(3, (ch * dpr * 1.3) / 140)) * (lite ? 0.75 : 1);
        const vs = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }';
        const fs = `uniform sampler2D map; uniform float uRev, uOp, uScan; varying vec2 vUv;
          void main(){ vec4 c = texture2D(map, vUv); float y = 1. - vUv.y, vis = step(y, uRev);
            float edge = smoothstep(uRev - .1, uRev, y) * vis * step(uRev, .999);
            float sc = exp(-pow((vUv.y - uScan) * 30., 2.));
            vec3 col = c.rgb + vec3(1., .3, .6) * edge * .5 + vec3(.5, .6, .8) * sc * .06;
            gl_FragColor = vec4(col, c.a * vis * uOp); }`;
        cards.forEach((o, i) => {
          const a = cardAt(i), cv = drawCard(o, sc, cw / ch), geo = new THREE.PlaneGeometry(S(cw, z), S(ch, z)), at3 = P(a.x + cw / 2, a.y + ch / 2, z);
          kill.push(geo);
          const layer = (can, order) => {
            const tex = new THREE.CanvasTexture(can); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
            const mat = new THREE.ShaderMaterial({ uniforms: { map: { value: tex }, uRev: { value: 0 }, uOp: { value: 0 }, uScan: { value: -1 } },
              vertexShader: vs, fragmentShader: fs, transparent: true, depthWrite: false, depthTest: false });
            const mesh = new THREE.Mesh(geo, mat); mesh.position.copy(at3); mesh.renderOrder = order;
            group.add(mesh); kill.push(tex, mat); return mat;
          };
          cardItems.push({ back: layer(cv.back, -20), front: layer(cv.front, 9), d: 0.04 + a.c * 0.1 + a.r * 0.06, i });
        });
      }

      /* the header plate (the reference's "X FEED POST" line): the bot's real numbers as top tags */
      let head = null;
      {
        const lit = D.edge && D.edge.bots && D.edge.bots.lit, hw = w - 2 * m - 2 * gap, hh = port ? 40 : 48;
        const can = drawHeader(D, f, lit, hw, hh, U.uPx.value * (lite ? 1 : 1.5));
        if (can) {
          const z = -0.2, tex = new THREE.CanvasTexture(can); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
          const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0, depthWrite: false, depthTest: false });
          const mesh = new THREE.Mesh(new THREE.PlaneGeometry(S(hw, z), S(hh, z)), mat);
          mesh.position.copy(P(m + gap + hw / 2, (port ? 64 : h * 0.085) + hh / 2, z)); mesh.renderOrder = 15;
          group.add(mesh); kill.push(tex, mat, mesh.geometry); head = mat;
        }
      }

      /* the ropes: every 5-minute bar of the newest session = one hair (a thin ribbon a few px wide, drawn in screen px) */
      const K = cols + 1, n = bars.length, SEG = lite ? 30 : 56, pitch = cw + gap;
      let hairMat = null, hairPos = null;
      /* the ropes hang from just under the header plate (as in the reference); a phone's ropes sit twice as close, so each hair is a
       * little dimmer there and the rope narrower, or the knots would wash out the cards */
      const yA = port ? 96 : h * 0.085 + 44, yB = port ? 0.66 * h : 0.7 * h, halfW = gap * (port ? 0.72 : 0.8), dens = port ? 0.84 : 1.02;
      const cab = []; for (let i = 0; i < K; i++) cab.push({ x: m + gap / 2 + i * (cw + gap), v: 0, up: 0, ph: rnd() * 6.283, pf: 1.1 + rnd() * 0.7 });
      const sparks = [];   // [x, y, size, r, g, b, seed, z]: design px, world z
      const rideH = { start: new Int32Array(n), k0: new Float32Array(n), spd: new Float32Array(n), seed: new Float32Array(n), sz: new Float32Array(n), col: new Float32Array(n * 3) };
      if (n) {
        let vmax = 1, rmax = 1e-6; const rg = new Float32Array(n);
        for (let i = 0; i < n; i++) { const b = bars[i]; vmax = Math.max(vmax, b.v); rg[i] = isFinite(b.h - b.l) ? Math.max(0, b.h - b.l) : 0; rmax = Math.max(rmax, rg[i]); }
        const rmed = Array.from(rg).sort((x, y) => x - y)[n >> 1];
        const nv = n * (SEG + 1) * 2, pos = new Float32Array(nv * 3), sd = new Float32Array(nv * 2), aS = new Float32Array(nv * 4), col = new Float32Array(nv * 3);
        const idx = new (nv > 65000 ? Uint32Array : Uint16Array)(n * SEG * 6);
        const teal = new THREE.Color(0x2fe6d2), pink = new THREE.Color(0xff2e7e), white = new THREE.Color(0xf2f6ff);
        const s1 = Math.round(SEG * 0.26), s2 = Math.round(SEG * 0.68);
        let v = 0, ii = 0;
        for (let i = 0; i < n; i++) {
          const b = bars[i], ci = Math.min(K - 1, Math.floor((i * K) / n)), c = cab[ci];
          const i0 = Math.ceil((ci * n) / K), i1 = Math.ceil(((ci + 1) * n) / K), mm = Math.max(1, i1 - i0);
          /* every strand is mostly white light, tinted teal (closed up) or pink (closed down); the busiest bars burn white-hot */
          const u = (i - i0 + 0.5) / mm - 0.5, q = b.v / vmax, up = b.c >= b.o, base = up ? teal : pink, hot = 0.4 + 0.52 * Math.pow(q, 1.1);
          const cr = base.r + (white.r - base.r) * hot, cg = base.g + (white.g - base.g) * hot, cb = base.b + (white.b - base.b) * hot;
          const bright = (0.3 + 0.6 * Math.pow(q, 0.85)) * dens, len = (0.34 + 0.66 * Math.pow(q, 0.8)) * (yB - yA);
          const y0 = yA + rnd() * (yB - yA - len), y1 = y0 + len, seed = rnd(), wpx = port ? 1.0 + 1.25 * q : 1.15 + 1.5 * q;
          /* the braid: every hair winds around its rope's axis at its own twist and phase, so the hairs cross like a rope's strands */
          const bph = rnd() * 6.283, bfr = (1.5 + rnd() * 1.8) * (rnd() < 0.5 ? -1 : 1), bam = 0.55 + 0.45 * rnd();
          const peel = rnd() < 0.24 ? (u < 0 ? -1 : 1) * (1.1 + rnd() * 2.4) : 0, pc = y0 + (0.2 + rnd() * 0.6) * len, ps = 40 + rnd() * 90;
          /* a breakout bar (closed outside the bar before it, on at least the median range) leaves its rope and crosses to the next one */
          const brk = i > 0 && (b.c > bars[i - 1].h || b.c < bars[i - 1].l) && rg[i] >= rmed;
          const dir = ci === 0 ? 1 : ci === K - 1 ? -1 : up ? 1 : -1, xc0 = y0 + (0.26 + 0.3 * rnd()) * len, xc1 = xc0 + (0.3 + 0.2 * rnd()) * len;
          c.v += b.v; if (up) c.up += b.v;
          /* its spark: rides down the same hair (size = the bar's volume, speed = its range) */
          rideH.start[i] = v; rideH.k0[i] = rnd(); rideH.spd[i] = 0.03 + 0.09 * (rg[i] / rmax); rideH.seed[i] = seed; rideH.sz[i] = 2.6 + 3.2 * Math.sqrt(q);
          rideH.col[i * 3] = Math.min(1, cr + 0.3); rideH.col[i * 3 + 1] = Math.min(1, cg + 0.3); rideH.col[i * 3 + 2] = Math.min(1, cb + 0.3);
          for (let s = 0; s <= SEG; s++) {
            const k = s / SEG, py = y0 + (y1 - y0) * k;
            const env = (port ? 0.3 : 0.2) + (port ? 0.7 : 0.8) * (0.5 + 0.5 * Math.sin((py / h) * 6.283 * c.pf + c.ph));   // the rope pinches into bright knots and bulges
            const braid = Math.sin((py / h) * 6.283 * bfr + bph) * bam;
            const wig = (H.noise1(py / 150 + i * 3.7, 3) - 0.5) * gap * 0.3;
            const pl = peel ? peel * gap * Math.exp(-Math.pow((py - pc) / ps, 2)) : 0;
            const xm = brk ? H.smooth(xc0, xc1, py) : 0, cross = dir * pitch * xm, dim = 1 - 1.6 * xm * (1 - xm);   // thinner light mid-crossing
            const px = c.x + (braid * 0.8 + u * 0.4) * halfW * env + wig * env + pl + cross;
            const p3 = P(px, py, 0);
            for (let e = 0; e < 2; e++) {
              const j = v + s * 2 + e;
              pos[j * 3] = p3.x; pos[j * 3 + 1] = p3.y; pos[j * 3 + 2] = 0;
              sd[j * 2] = e ? 1 : -1; sd[j * 2 + 1] = k;
              aS[j * 4] = seed; aS[j * 4 + 1] = wpx; aS[j * 4 + 2] = bright; aS[j * 4 + 3] = q;
              col[j * 3] = cr * dim; col[j * 3 + 1] = cg * dim; col[j * 3 + 2] = cb * dim;
            }
            if (q > 0.16 && (s === s1 || s === s2) && rnd() < 0.6) sparks.push([px, py, 2.4 + 2.8 * q, Math.min(1, cr + 0.25), Math.min(1, cg + 0.25), Math.min(1, cb + 0.25), rnd(), 0.05]);
          }
          for (let s = 0; s < SEG; s++) { const a = v + s * 2; idx[ii++] = a; idx[ii++] = a + 1; idx[ii++] = a + 2; idx[ii++] = a + 1; idx[ii++] = a + 3; idx[ii++] = a + 2; }
          v += (SEG + 1) * 2;
        }
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aSd', new THREE.BufferAttribute(sd, 2));
        g.setAttribute('aS', new THREE.BufferAttribute(aS, 4)); g.setAttribute('aC', new THREE.BufferAttribute(col, 3));
        g.setIndex(new THREE.BufferAttribute(idx, 1));
        const mat = new THREE.ShaderMaterial({
          uniforms: { uT: U.uT, uRes: U.uRes, uPx: U.uPx, uOn: { value: 0 } },
          vertexShader: `attribute vec2 aSd; attribute vec4 aS; attribute vec3 aC; uniform float uT; uniform vec2 uRes; uniform float uPx;
            varying vec3 vC; varying float vK; varying float vSide; varying float vY; varying vec4 vS;
            void main(){ vec3 p = position;
              p.x += sin(p.y * .8 + uT * .7 + aS.x * 6.283) * .018 + sin(p.y * 2.3 - uT * 1.2 + aS.x * 17.) * .007;
              vec4 c = projectionMatrix * modelViewMatrix * vec4(p, 1.);
              c.x += aSd.x * aS.y * uPx / uRes.x * c.w;
              vC = aC; vK = aSd.y; vSide = aSd.x; vY = p.y; vS = aS; gl_Position = c; }`,
          fragmentShader: `uniform float uT; uniform float uOn; varying vec3 vC; varying float vK; varying float vSide; varying float vY; varying vec4 vS;
            void main(){ float edge = 1. - vSide * vSide;
              float ends = smoothstep(0., .14, vK) * (1. - smoothstep(.8, 1., vK));
              float sh = .7 + .3 * sin(vY * 5.3 + vS.x * 31. + uT * 3.6) * sin(vY * 1.3 + uT * 1.4 + vS.x * 9.);
              float fl = .84 + .16 * sin(uT * (7. + vS.x * 9.) + vS.x * 50.);
              float pk = pow(max(0., sin(vY * .7 + uT * (1.6 + vS.x * 1.4) + vS.x * 40.)), 36.) * (1. + 2.2 * vS.w);
              float a = vS.z * edge * ends * (sh * fl + pk) * uOn;
              gl_FragColor = vec4(vC * a, 1.); }`,
          transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
        });
        const mesh = new THREE.Mesh(g, mat); mesh.frustumCulled = false; mesh.renderOrder = 4; group.add(mesh); kill.push(g, mat);
        hairMat = mat; hairPos = pos;
      }

      /* each rope's soft halo: its share of the session's volume, tinted by its up / down mix (pink - white - teal, never violet) */
      let haloMat = null;
      if (n) {
        let cmax = 1; for (const c of cab) cmax = Math.max(cmax, c.v);
        const pos = [], at4 = [], cl = [], ix = [], PKc = [1, 0.3, 0.6], WHc = [0.93, 0.96, 1], TLc = [0.3, 0.92, 0.84];
        cab.forEach((c, i) => {
          const share = c.v / cmax, upk = c.v ? c.up / c.v : 0.5, wpx = gap * (port ? 1.7 + 1.4 * share : 2.2 + 1.8 * share);
          const A = upk < 0.5 ? PKc : WHc, B = upk < 0.5 ? WHc : TLc, k = upk < 0.5 ? upk * 2 : (upk - 0.5) * 2;
          const inten = (0.09 + 0.16 * Math.pow(share, 1.2)) * (port ? 0.85 : 1);
          const r = (A[0] + (B[0] - A[0]) * k) * inten, gg = (A[1] + (B[1] - A[1]) * k) * inten, bb = (A[2] + (B[2] - A[2]) * k) * inten;
          const corners = [[-1, 0], [1, 0], [-1, 1], [1, 1]], b0 = pos.length / 3;
          for (const [sx, kk] of corners) {
            const p = P(c.x + sx * wpx / 2, yA + (yB - yA) * kk, -0.1); pos.push(p.x, p.y, p.z); at4.push(sx, kk, i * 0.37, 0); cl.push(r, gg, bb);
          }
          ix.push(b0, b0 + 1, b0 + 2, b0 + 1, b0 + 3, b0 + 2);
        });
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('aA', new THREE.Float32BufferAttribute(at4, 4));
        g.setAttribute('aC', new THREE.Float32BufferAttribute(cl, 3)); g.setIndex(ix);
        haloMat = new THREE.ShaderMaterial({
          uniforms: { uT: U.uT, uOn: { value: 0 } },
          vertexShader: `attribute vec4 aA; attribute vec3 aC; varying vec4 vA; varying vec3 vC; varying float vY;
            void main(){ vA = aA; vC = aC; vY = position.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
          fragmentShader: `uniform float uT; uniform float uOn; varying vec4 vA; varying vec3 vC; varying float vY;
            void main(){ float x = vA.x; float g = exp(-x * x * 5.) * .7 + exp(-x * x * 30.) * .45 + exp(-x * x * 160.) * .2;
              float ends = smoothstep(0., .25, vA.y) * (1. - smoothstep(.7, 1., vA.y));
              float sh = .75 + .25 * sin(vY * 1.9 + uT * 2.1 + vA.z * 7.) * sin(uT * 5.3 + vA.z * 11.);
              float a = g * ends * sh * uOn; gl_FragColor = vec4(vC * a, 1.); }`,
          transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
        });
        const mesh = new THREE.Mesh(g, haloMat); mesh.frustumCulled = false; mesh.renderOrder = 3; group.add(mesh); kill.push(g, haloMat);
      }

      /* the web: thin lines from every row of a card to every row of the card its numbers feed (same column: the rows fan into a knot on
       * the rope beside them); a spark sits on each line end, some ride the lines */
      let netMat = null; const pkt = [];   // [ax, ay, az, bx, by, bz, speed, phase, r, g, b]
      {
        const lp = [], lc = [], zL = -0.3, used = new Set();
        const rowAt = (i, r) => { const A = cardAt(i), ry = rowY(cards[i]); return A.y + (ch * ry[Math.max(0, Math.min(ry.length - 1, r))]) / 140; };
        const WH = [0.84, 0.9, 1], TL = [0.42, 0.95, 0.88], PK = [1, 0.38, 0.68];
        const seg = (x0, y0, x1, y1, c, k) => {
          const a = P(x0, y0, zL), b = P(x1, y1, zL);
          lp.push(a.x, a.y, a.z, b.x, b.y, b.z); lc.push(c[0] * k * 0.5, c[1] * k * 0.5, c[2] * k * 0.5, c[0] * k, c[1] * k, c[2] * k);
          if (rnd() < 0.4) { const fr = 0.2 + 0.6 * rnd(); sparks.push([x0 + (x1 - x0) * fr, y0 + (y1 - y0) * fr, 2.2 + 1.6 * rnd(), c[0], c[1], c[2], rnd(), zL]); }
          if (rnd() < (lite ? 0.22 : 0.34)) pkt.push([a.x, a.y, a.z, b.x, b.y, b.z, 0.16 + 0.26 * rnd(), rnd(), Math.min(1, c[0] + 0.15), Math.min(1, c[1] + 0.1), Math.min(1, c[2] + 0.1)]);
        };
        const dot = (x, y, big) => { const key = Math.round(x) + ':' + Math.round(y); if (used.has(key)) return; used.add(key); sparks.push([x, y, big ? 4 + 1.6 * rnd() : 2.6 + 1.4 * rnd(), 1, 0.95, 0.98, rnd(), zL]); };
        EDGES.forEach(([ka, kb], e) => {
          const ia = at(ka), ib = at(kb); if (ia < 0 || ib < 0) return;
          const A = cardAt(ia), B = cardAt(ib), na = (cards[ia].rows || []).length, nb = (cards[ib].rows || []).length;
          const hotE = PATH.has(ka + '>' + kb), c = hotE ? PK : e % 3 === 1 ? TL : WH, k = hotE ? 0.66 : 0.36 + 0.22 * rnd();
          if (A.c === B.c) {
            const side = A.c === 0 ? 1 : A.c === cols - 1 ? -1 : e % 2 ? 1 : -1;
            const ex = side > 0 ? A.x + cw : A.x, hx = ex + side * gap * (0.38 + 0.24 * rnd()), hy = (rowAt(ia, 1) + rowAt(ib, 1)) / 2 + (rnd() - 0.5) * rgap;
            for (let r = 0; r < na; r++) { const y = rowAt(ia, r); seg(ex, y, hx, hy, c, k); dot(ex, y); }
            for (let r = 0; r < nb; r++) { const y = rowAt(ib, r); seg(hx, hy, ex, y, c, k); dot(ex, y); }
            dot(hx, hy, true);
          } else {
            const ax = B.c > A.c ? A.x + cw : A.x, bx = B.c > A.c ? B.x : B.x + cw;
            for (let r = 0; r < na; r++) for (let q = 0; q < nb; q++) {
              if (lite && r !== q) continue;
              const ya = rowAt(ia, r), yb = rowAt(ib, q); seg(ax, ya, bx, yb, c, k * (r === q ? 1 : 0.72)); dot(ax, ya); dot(bx, yb);
            }
          }
        });
        if (lp.length) {
          const net = H.lines(new Float32Array(lp), new Float32Array(lc), { opacity: 0 }); net.renderOrder = 2; group.add(net); kill.push(net.geometry, net.material);
          netMat = net.material;
        }
      }

      /* the funnel's two cards (setups seen, killed by the stop-size rule) wear the reference's hot-pink glowing frame */
      const frames = [];
      cards.forEach((o, i) => {
        if (!o.hot) return;
        const a = cardAt(i), z = -0.4, pad = Math.max(16, Math.min(30, ch * 0.32)), rad = (8 / 140) * ch;
        const mat = new THREE.ShaderMaterial({
          uniforms: { uT: U.uT, uOn: { value: 0 }, uSeed: { value: frames.length * 0.37 + 0.11 }, uPxW: { value: S(1, z) }, uR: { value: S(rad, z) }, uPad: { value: S(pad, z) },
            uB: { value: new THREE.Vector2(S(cw, z) / 2, S(ch, z) / 2) }, uF: { value: new THREE.Vector2(S(cw + 2 * pad, z), S(ch + 2 * pad, z)) } },
          vertexShader: 'uniform vec2 uF; varying vec2 vP; void main(){ vP = (uv - .5) * uF; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
          fragmentShader: `uniform float uT; uniform float uOn; uniform float uSeed; uniform float uPxW; uniform float uR; uniform float uPad; uniform vec2 uB; varying vec2 vP;
            void main(){ vec2 q = abs(vP) - uB + uR; float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.) - uR, o = max(d, 0.), px = uPxW;
              float core = exp(-abs(d) / (.9 * px)), stroke = exp(-abs(d) / (3. * px));
              float halo = step(0., d) * (exp(-o / (6. * px)) * .5 + exp(-o / (17. * px)) * .2) * (1. - smoothstep(.5, 1., o / uPad));
              float inner = d < 0. ? exp(d / (5. * px)) * .14 : 0.;
              float an = atan(vP.y / uB.y, vP.x / uB.x);   /* two glints chase round the frame */
              float g = pow(.5 + .5 * cos(an - uT * 1.1 - uSeed * 6.283), 24.) + .7 * pow(.5 + .5 * cos(an + uT * .8 + uSeed * 3. + 2.), 30.);
              vec3 pink = vec3(1., .15, .5), hot = vec3(1., .6, .8);
              vec3 col = pink * (stroke * 1.15 + halo * 1.1 + inner) + hot * core * (.45 + 1.3 * g) + hot * stroke * g * .45;
              gl_FragColor = vec4(col * (.9 + .1 * sin(uT * 3.7 + uSeed * 11.)) * uOn, 1.); }`,
          transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
        });
        const geo = new THREE.PlaneGeometry(S(cw + 2 * pad, z), S(ch + 2 * pad, z));
        const mesh = new THREE.Mesh(geo, mat); mesh.position.copy(P(a.x + cw / 2, a.y + ch / 2, z)); mesh.renderOrder = 5; mesh.frustumCulled = false;
        group.add(mesh); kill.push(geo, mat);
        frames.push({ mat, d: 0.34 + a.c * 0.1 + a.r * 0.06 });
      });

      /* the one capsule left: trades taken, on the funnel's scale (4 of 124 = a glowing orb), in the gap right above the pace card */
      let orb = null;
      if (f && f.taken != null && f.seen > 0) {
        const ip = at('pace'), A = ip >= 0 ? cardAt(ip) : { x: w / 2 - cw / 2, y: top + ch + rgap };
        const Lmax = w - 2 * m - 22, ph = port ? 20 : 26, pad = port ? 26 : 32, z = 0.15;
        const L = Math.max(0, Math.min(1, f.taken / f.seen)) * Lmax, cy = A.y - rgap / 2, x0 = A.x + cw / 2 - L / 2;
        const mat = new THREE.ShaderMaterial({
          uniforms: { uT: U.uT, uL: { value: S(L, z) }, uH: { value: S(ph, z) }, uPad: { value: S(pad, z) }, uPxW: { value: S(1, z) }, uRev: { value: 0 }, uSeed: { value: 0.62 }, uOn: { value: 0 } },
          vertexShader: `uniform float uL; uniform float uH; uniform float uPad; varying vec2 vP;
            void main(){ vP = vec2(uv.x * (uL + 2. * uPad) - uPad, (uv.y - .5) * (uH + 2. * uPad)); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
          fragmentShader: `uniform float uT; uniform float uL; uniform float uH; uniform float uPad; uniform float uPxW; uniform float uRev; uniform float uSeed; uniform float uOn; varying vec2 vP;
            void main(){ float Lc = uL * uRev; float r = min(uH * .5, Lc * .5); if (Lc <= 0.) discard;
              float x0 = (uL - Lc) * .5, x1 = (uL + Lc) * .5;
              vec2 a = vec2(x0 + r, 0.), b = vec2(max(x0 + r, x1 - r), 0.); vec2 pa = vP - a, ba = b - a;
              float hh = clamp(dot(pa, ba) / max(1e-5, dot(ba, ba)), 0., 1.); float d = length(pa - ba * hh) - r;
              float px = uPxW, stroke = exp(-abs(d) / (.9 * px)) + .3 * exp(-abs(d) / (3. * px));
              float fill = d < 0. ? .05 + .08 * smoothstep(-r, r * .2, vP.y) : 0.;
              float halo = (exp(-max(d, 0.) / (6. * px)) * .3 + exp(-max(d, 0.) / (18. * px)) * .09) * (1. - smoothstep(.45, .95, max(d, 0.) / uPad));
              float gx = x0 + fract(uT * .32 + uSeed) * (Lc + 160. * px) - 80. * px;
              float gl = exp(-pow((vP.x - gx) / (30. * px), 2.)) * (stroke + fill * 2.);
              vec3 pink = vec3(1., .16, .5), hot = vec3(1., .7, .85);
              vec3 col = pink * (stroke * 1.1 + fill + halo) + hot * (gl * .7 + stroke * .14);
              float tip = (exp(-pow((vP.x - x1 + r) / (4. * px), 2.)) + exp(-pow((vP.x - x0 - r) / (4. * px), 2.))) * exp(-pow(vP.y / (r + 1e-4), 2.)) * .5;
              col += hot * tip * (r < uH * .49 ? 2.2 : 1.);
              /* the orb (a stage too small for a capsule) wears the reference's thin halo ring */
              float orb = step(uL, uH * 1.5), ring = exp(-pow((d - uPad * .6) / (1.1 * px), 2.)) * (.42 + .12 * sin(uT * 2.3 + uSeed * 9.));
              col += pink * ring * orb * smoothstep(.6, 1., uRev);
              float k = (.92 + .08 * sin(uT * 6.1 + uSeed * 20.)) * uOn; gl_FragColor = vec4(min(col * k, vec3(1.)), 1.); }`,
          transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
        });
        const geo = new THREE.PlaneGeometry(1, 1); geo.translate(0.5, 0, 0);
        const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false;
        mesh.position.copy(P(x0, cy, z)); mesh.position.x -= S(pad, z);
        mesh.scale.set(S(L + 2 * pad, z), S(ph + 2 * pad, z), 1); mesh.renderOrder = 6;
        group.add(mesh); kill.push(geo, mat);
        /* the number tag rides just right of the orb, centred on its line (the tag box is 22 px tall, drawn 22 px above its anchor) */
        orb = { mat, mesh, x: mesh.position.x, end: P(x0 + L + Math.max(6, ph * 0.3), cy + 11, z), d: 0.7 };
      }

      /* fixed sparks: on the busiest hairs, on every line end and knot, some along the lines; plus faint dust drifting down */
      let sparkMat = null;
      {
        const nd = lite ? 160 : 380, N = sparks.length + nd, pos = new Float32Array(N * 3), cl = new Float32Array(N * 3), sz = new Float32Array(N), sdd = new Float32Array(N);
        sparks.forEach((s, i) => { const p = P(s[0], s[1], s[7]); pos[i * 3] = p.x; pos[i * 3 + 1] = p.y; pos[i * 3 + 2] = p.z; cl[i * 3] = s[3]; cl[i * 3 + 1] = s[4]; cl[i * 3 + 2] = s[5]; sz[i] = s[2]; sdd[i] = s[6]; });
        for (let i = sparks.length; i < N; i++) {
          const p = P(rnd() * w, yA + rnd() * (yB - yA), -0.2 - rnd() * 1.2), pk = rnd() < 0.3;
          pos[i * 3] = p.x; pos[i * 3 + 1] = p.y; pos[i * 3 + 2] = p.z; cl[i * 3] = pk ? 0.9 : 0.55; cl[i * 3 + 1] = pk ? 0.3 : 0.65; cl[i * 3 + 2] = pk ? 0.55 : 0.8;
          sz[i] = 1 + rnd() * 1.4; sdd[i] = 10 + rnd();   // seed > 9 = dust (drifts)
        }
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aC', new THREE.BufferAttribute(cl, 3));
        g.setAttribute('aSz', new THREE.BufferAttribute(sz, 1)); g.setAttribute('aSeed', new THREE.BufferAttribute(sdd, 1));
        const span = (yB - yA) / ppu, ylo = (h / 2 - yB) / ppu;
        sparkMat = new THREE.ShaderMaterial({
          uniforms: { uT: U.uT, uPx: U.uPx, uOn: { value: 0 }, uSpan: { value: span }, uLo: { value: ylo } },
          vertexShader: `attribute vec3 aC; attribute float aSz; attribute float aSeed; uniform float uT; uniform float uPx; uniform float uSpan; uniform float uLo;
            varying vec3 vC; varying float vA; varying float vD;
            void main(){ vec3 p = position; float s = fract(aSeed) ; float dust = step(9., aSeed); vD = dust;
              p.y = mix(p.y, uLo + mod(p.y - uLo - uT * (.08 + .1 * s), uSpan), dust);
              float tw = .55 + .45 * sin(uT * (3. + 6. * s) + s * 60.); tw = mix(tw * tw * 1.6, .35 + .3 * tw, dust);
              vC = aC; vA = tw; vec4 mv = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * mv;
              gl_PointSize = max(1., aSz * uPx * (.7 + .5 * tw)); }`,
          fragmentShader: `uniform float uOn; varying vec3 vC; varying float vA; varying float vD;
            void main(){ vec2 q = gl_PointCoord - .5; float d = length(q); float a = 1. - smoothstep(0., .5, d);
              a = (a * a * mix(.55, 1., vD) + exp(-d * d * 30.) * (1. - vD)) * vA * uOn;   /* a spark has a white-hot core, dust is soft */
              gl_FragColor = vec4(vC * a, 1.); }`,
          transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
        });
        const pts = new THREE.Points(g, sparkMat); pts.frustumCulled = false; pts.renderOrder = 8; group.add(pts); kill.push(g, sparkMat);
      }

      /* riding sparks: one per bar down its own hair, plus packets along some web lines (positions updated each frame, no allocation) */
      let ride = null;
      {
        const nh = hairPos ? n : 0, np = pkt.length, N = nh + np;
        if (N) {
          const pos = new Float32Array(N * 3), kk = new Float32Array(N), cl = new Float32Array(N * 3), sz = new Float32Array(N), sd = new Float32Array(N);
          const k0 = new Float32Array(N), spd = new Float32Array(N), st = new Int32Array(N), la = new Float32Array(np * 6);
          for (let i = 0; i < nh; i++) {
            k0[i] = rideH.k0[i]; spd[i] = rideH.spd[i]; sz[i] = rideH.sz[i]; sd[i] = rideH.seed[i]; st[i] = rideH.start[i];
            cl[i * 3] = rideH.col[i * 3]; cl[i * 3 + 1] = rideH.col[i * 3 + 1]; cl[i * 3 + 2] = rideH.col[i * 3 + 2];
          }
          for (let j = 0; j < np; j++) {
            const p = pkt[j], i = nh + j; for (let e = 0; e < 6; e++) la[j * 6 + e] = p[e];
            spd[i] = p[6]; k0[i] = p[7]; sd[i] = p[7]; sz[i] = 2.8 + 1.4 * p[7]; cl[i * 3] = p[8]; cl[i * 3 + 1] = p[9]; cl[i * 3 + 2] = p[10];
          }
          const g = new THREE.BufferGeometry();
          const pa = new THREE.BufferAttribute(pos, 3), ka = new THREE.BufferAttribute(kk, 1);
          pa.setUsage(THREE.DynamicDrawUsage); ka.setUsage(THREE.DynamicDrawUsage);
          g.setAttribute('position', pa); g.setAttribute('aK', ka); g.setAttribute('aC', new THREE.BufferAttribute(cl, 3));
          g.setAttribute('aSz', new THREE.BufferAttribute(sz, 1)); g.setAttribute('aSeed', new THREE.BufferAttribute(sd, 1));
          const mat = new THREE.ShaderMaterial({
            uniforms: { uT: U.uT, uPx: U.uPx, uOn: { value: 0 } },
            vertexShader: `attribute vec3 aC; attribute float aSz; attribute float aK; attribute float aSeed; uniform float uT; uniform float uPx; uniform float uOn;
              varying vec3 vC; varying float vA;
              void main(){ float e = smoothstep(0., .1, aK) * (1. - smoothstep(.84, 1., aK));
                float tw = .72 + .28 * sin(uT * (4. + 5. * aSeed) + aSeed * 50.);
                vC = aC; vA = e * tw * uOn; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
                gl_PointSize = max(1., aSz * uPx * (.85 + .3 * tw)); }`,
            fragmentShader: `varying vec3 vC; varying float vA;
              void main(){ float d = length(gl_PointCoord - .5); float a = 1. - smoothstep(0., .5, d), c = exp(-d * d * 30.);
                gl_FragColor = vec4(vC * (a * a * .5 + c) * vA, 1.); }`,
            transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
          });
          const pts = new THREE.Points(g, mat); pts.frustumCulled = false; pts.renderOrder = 8; group.add(pts); kill.push(g, mat);
          ride = { pos, kk, k0, spd, st, sd, la, nh, N, pa, ka, mat };
        }
      }

      return {
        group,
        update(t) {
          for (const it of cardItems) {
            const a = H.clamp((t - it.d) / 0.45, 0, 1), rv = H.easeOut(a), op = Math.min(1, a * 2.2);
            const per = 3.1 + (it.i % 4) * 0.6, ph = ((t + it.i * 0.53) % per) / per, sc = t > it.d + 0.5 ? 1.15 - ph * 1.3 : -1;
            it.back.uniforms.uRev.value = rv; it.back.uniforms.uOp.value = 0.86 * op; it.back.uniforms.uScan.value = sc;
            it.front.uniforms.uRev.value = rv; it.front.uniforms.uOp.value = op; it.front.uniforms.uScan.value = sc;
          }
          if (head) head.opacity = 0.92 * H.smooth(0.05, 0.45, t);
          if (hairMat) hairMat.uniforms.uOn.value = H.smooth(0, 0.5, t);
          if (haloMat) haloMat.uniforms.uOn.value = H.smooth(0.05, 0.8, t);
          if (netMat) netMat.opacity = (0.78 + 0.1 * Math.sin(t * 1.7)) * H.smooth(0.3, 0.9, t);
          if (sparkMat) sparkMat.uniforms.uOn.value = H.smooth(0.1, 0.7, t);
          for (const fr of frames) fr.mat.uniforms.uOn.value = H.smooth(fr.d, fr.d + 0.5, t);
          if (orb) {
            const a = H.clamp((t - orb.d) / 0.7, 0, 1), e = H.easeOut(a);
            orb.mat.uniforms.uRev.value = e; orb.mat.uniforms.uOn.value = Math.min(1, a * 3);
            orb.mesh.position.x = orb.x + Math.sin(t * 0.55 + 4.2) * 0.025 * e;
          }
          if (ride) {
            const R = ride, hp = hairPos;
            R.mat.uniforms.uOn.value = H.smooth(0.2, 0.8, t);
            for (let j = 0; j < R.N; j++) {
              let k = R.k0[j] + t * R.spd[j]; k -= Math.floor(k); R.kk[j] = k;
              if (j < R.nh) {
                const sF = k * SEG, s0 = Math.min(SEG - 1, Math.floor(sF)), fr = sF - s0, a = (R.st[j] + s0 * 2) * 3, b = a + 6, sd = R.sd[j];
                const y = hp[a + 1] + (hp[b + 1] - hp[a + 1]) * fr;
                R.pos[j * 3] = hp[a] + (hp[b] - hp[a]) * fr + Math.sin(y * 0.8 + t * 0.7 + sd * 6.283) * 0.018 + Math.sin(y * 2.3 - t * 1.2 + sd * 17) * 0.007;
                R.pos[j * 3 + 1] = y; R.pos[j * 3 + 2] = 0.02;
              } else {
                const q = (j - R.nh) * 6;
                R.pos[j * 3] = R.la[q] + (R.la[q + 3] - R.la[q]) * k; R.pos[j * 3 + 1] = R.la[q + 1] + (R.la[q + 4] - R.la[q + 1]) * k; R.pos[j * 3 + 2] = R.la[q + 2];
              }
            }
            R.pa.needsUpdate = true; R.ka.needsUpdate = true;
          }
        },
        orb,
        dispose() { for (const o of kill) o.dispose(); root.remove(group); },
      };
    }
    rebuild(ctx.w, ctx.h);

    const tmp = new THREE.Vector3();
    return {
      scene, camera, bloom: { strength: 0.95, radius: 0.32, threshold: 0.62 },
      resize(w, h) {
        U.uPx.value = dprOf(ctx); U.uRes.value.set(w * U.uPx.value, h * U.uPx.value);
        if (Math.abs(w / h - asp) > 0.12) rebuild(w, h);
      },
      dispose() { if (world) world.dispose(); world = null; },
      update(t) {
        U.uT.value = t;
        const e = H.easeOut(Math.min(1, t / 4.5));
        camera.position.set(0.1 * Math.sin(t * 0.23), 0.04 * Math.sin(t * 0.31 + 1), Z0 + 0.3 - 0.42 * e);
        root.rotation.y = -0.03 + 0.018 * Math.sin(t * 0.37);
        root.rotation.x = 0.012 * Math.sin(t * 0.29 + 0.5);
        root.updateMatrixWorld(true);
        world.update(t);
        if (lab) {
          const p = world.orb;
          if (!p) lab.show(false);
          else { lab.v.copy(tmp.copy(p.end).applyMatrix4(root.matrixWorld)); lab.v.x += p.mesh.position.x - p.x; lab.show(t > p.d + 0.55); }
        }
      },
    };
  },
};

/* ---------------------------------------------------------------------------------------------------------------- data */
function dprOf(ctx) { try { return ctx.renderer.getPixelRatio() || 1; } catch (e) { return 1; } }
function botName(D) { const l = D.edge && D.edge.bots && D.edge.bots.lit; return (l && l.name) || D.botName || 'Zlarior'; }
/** the newest session of the room's 5-minute bars (the bars after the last break of 40 min or more) */
function sessionBars(D) {
  const b = D.nq5 || []; if (!b.length) return [];
  let s = 0; for (let i = b.length - 1; i > 0; i--) if (b[i].t - b[i - 1].t >= 2400) { s = i; break; }
  return b.slice(s).filter((x) => x && isFinite(x.v) && isFinite(x.o) && isFinite(x.c));
}
/** Zlarior's setup funnel over the last 20 sessions (nq/lit_regime.json): killed = the stop-size rule's share of the setups seen */
function funnel(D) {
  const g = D.regime; if (!g || !(num(g.candidates) > 0)) return null;
  const seen = g.candidates, kp = num(g.killed_pct);
  return { seen, kp, killed: kp == null ? null : Math.round((seen * kp) / 100), taken: num(g.trades_20), sessions: g.sessions || 20,
    tpw: num(g.tpw), lo: g.design_lo, hi: g.design_hi, regime: g.regime, atr: num(g.atr_today), atrN: num(g.atr_normal), ratio: num(g.atr_ratio),
    kn: num(g.killed_normal_pct), kd: num(g.killed_drought_pct) };
}
function usd2(x) { if (x == null || !isFinite(x)) return '—'; const a = Math.abs(x), s = x < 0 ? '−' : '+'; return s + '$' + (a < 10 ? a.toFixed(2) : Math.round(a).toLocaleString('en-US')); }
/** the node cards, in pipeline order (column-major: what the bot sees -> its rules -> what it did). Values only from D. */
function cardData(D, H, bars, f) {
  const out = [], P = '#ff4f9a', T = '#35e0c8', G = '#ffc247', W = '#c3cad8';
  const M = (v) => (v >= 1e6 ? (v / 1e6).toFixed(2) + 'M' : v >= 1e3 ? (v / 1e3).toFixed(1) + 'K' : String(Math.round(v)));
  if (bars.length) {
    let hi = -Infinity, lo = Infinity, vol = 0, pk = bars[0], up = 0;
    for (const b of bars) { hi = Math.max(hi, b.h); lo = Math.min(lo, b.l); vol += b.v; if (b.v > pk.v) pk = b; if (b.c >= b.o) up++; }
    out.push({ key: 'feed', title: 'feed · nq.5m', dot: T, bar: T, rows: [['bars', H.int(bars.length)], ['from', H.et(bars[0].t)], ['to', H.et(bars[bars.length - 1].t)]] });
    out.push({ key: 'range', title: 'session · range', dot: W, bar: G, rows: [['high', H.pts(hi)], ['low', H.pts(lo)], ['range', Math.round(hi - lo) + ' pts', 'gold']] });
    out.push({ key: 'volume', title: 'volume · bars', dot: P, bar: P, rows: [['total', M(vol)], ['peak', H.et(pk.t)], ['up / down', `${up} / ${bars.length - up}`]] });
  }
  const lv = D.levels || [], pick = (k) => lv.find((l) => l && l.k === k);
  const L3 = ['pdh', 'poc', 'pdl'].map(pick).filter(Boolean);
  if (L3.length) out.push({ key: 'levels', title: 'levels · ref', dot: G, bar: G, rows: L3.map((l) => [String(l.k).toUpperCase(), H.pts(l.px), l.k === 'poc' ? 'acc' : '']) });
  if (f) {
    /* the funnel's two cards: a bar on one scale (setups seen = full), the reference's pink row at the foot of a picked card */
    out.push({ key: 'scan', title: 'scan · setups', dot: P, bar: P, hot: true, band: { text: `${H.int(f.seen)} setups seen`, k: 1 },
      rows: [['seen', H.int(f.seen), 'acc'], ['sessions', H.int(f.sessions)], ['per session', (f.seen / Math.max(1, f.sessions)).toFixed(1)]] });
    out.push({ key: 'rule', title: 'rule · stop_size', dot: P, bar: P, hot: f.killed != null, band: f.killed == null ? null : { text: `${H.int(f.killed)} killed of ${H.int(f.seen)}`, k: f.killed / f.seen },
      rows: [['killed', f.kp == null ? '—' : f.kp.toFixed(1) + '%', 'down'], ['normal', f.kn == null ? '—' : f.kn.toFixed(1) + '%'], ['drought', f.kd == null ? '—' : f.kd.toFixed(1) + '%']] });
    out.push({ key: 'regime', title: 'regime · atr', dot: G, bar: G, rows: [['today', f.atr == null ? '—' : f.atr.toFixed(1) + ' pts'], ['normal', f.atrN == null ? '—' : f.atrN.toFixed(1) + ' pts'], ['state', String(f.regime || '—'), 'gold']] });
    out.push({ key: 'pace', title: 'pace · trades', dot: T, bar: T, rows: [['taken', H.int(f.taken), 'acc'], ['per week', f.tpw == null ? '—' : f.tpw.toFixed(1)], ['design', f.lo != null && f.hi != null ? `${f.lo}–${f.hi}/wk` : '—']] });
  }
  const bots = (D.edge && D.edge.bots) || {};
  for (const id of ['lit', 'atlas']) {
    const b = bots[id]; if (!b || H.hidden(b.name || id)) continue;
    out.push({ key: 'edge_' + id, title: 'edge · ' + String(b.name || id).toLowerCase(), dot: b.pf >= 1 ? T : P, bar: b.pf >= 1 ? T : P,
      rows: [['PF', num(b.pf) == null ? '—' : b.pf.toFixed(2), b.pf >= 1 ? 'up' : 'down'], ['$/month', H.usd(b.usd_month, true), b.usd_month >= 0 ? 'up' : 'down'], ['win', num(b.win) == null ? '—' : b.win.toFixed(0) + '%']] });
  }
  const tr = (D.trades && D.trades.trades) || [];
  for (const bot of ['LIT', 'ATLAS']) {
    let last = null;
    for (const x of tr) if (x && x.bot === bot && /^live\./.test(String(x.id || '')) && (!last || x.t > last.t)) last = x;
    if (!last) continue;
    out.push({ key: 'last_' + bot.toLowerCase(), title: 'last call · ' + bot.toLowerCase(), dot: W, bar: last.usd >= 0 ? T : P,
      rows: [['when', `${String(last.day || '').slice(5)} ${last.hm || ''}`], ['side', String(last.side || '').toLowerCase(), last.side === 'LONG' ? 'up' : 'down'], ['result', `${String(last.k || '').toLowerCase()} ${usd2(last.usd)}`, last.usd >= 0 ? 'up' : 'down']] });
  }
  return out;
}

/* ---------------------------------------------------------------------------------------------------------------- drawing */
function rr(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
function fit(g, s, maxW) { s = String(s); if (g.measureText(s).width <= maxW) return s; while (s.length > 1 && g.measureText(s + '…').width > maxW) s = s.slice(0, -1); return s + '…'; }
/** a card's row centres in card units (of 140 tall); a card with a funnel bar packs its rows a little tighter */
function rowY(o) { const b = !!o.band; return (o.rows || []).map((_, i) => (b ? 45 : 48) + i * (b ? 21 : 25)); }
/** text that fits: the largest size from `big` down to `small` at which s fits maxW (12-17 review: the card text was ~7 px on a phone and
 *  cut words like "stop_si…" / "per sessi…"; now about a fifth bigger, a long word shrinks a little instead of losing letters) */
function fitSize(g, s, maxW, big, small, wt) {
  g.font = `${wt} ${big}px ${MONO}`; const w = g.measureText(s).width;
  return w <= maxW ? big : Math.max(small, Math.floor((big * maxW / w) * 4) / 4);
}
/** one node card (the reference's dark navy card: a coloured square, the title, three key / value rows, a short accent bar or, on a
 *  picked card, the pink funnel bar). Two layers: back = the panel (drawn under the ropes), front = the words (drawn over them). */
function drawCard(o, S, aspect) {
  const Uh = 140, Uw = Math.round(Uh * aspect);
  const mk = () => { const c = document.createElement('canvas'); c.width = Math.max(8, Math.round(Uw * S)); c.height = Math.max(8, Math.round(Uh * S)); const g = c.getContext('2d'); g.scale(S, S); g.textBaseline = 'middle'; return { c, g }; };
  const B = mk(), F = mk(), b = B.g, g = F.g;
  rr(b, 1.5, 1.5, Uw - 3, Uh - 3, 8); b.fillStyle = o.hot ? 'rgba(32,8,18,.9)' : 'rgba(15,20,33,.88)'; b.fill();
  b.lineWidth = 1.6; b.strokeStyle = o.hot ? 'rgba(255,79,154,.6)' : 'rgba(140,160,200,.24)'; b.stroke();
  b.fillStyle = o.hot ? 'rgba(255,60,140,.06)' : 'rgba(255,255,255,.035)'; b.fillRect(3, 3, Uw - 6, 30);
  /* the words: each on a soft dark plate the colour of the panel, so a bright strand crossing a number never washes it out */
  const plate = (x, y, w, h) => { rr(g, x, y, w, h, 4); g.fillStyle = o.hot ? 'rgba(22,6,13,.66)' : 'rgba(8,11,19,.66)'; g.fill(); };
  const tz = fitSize(g, o.title, Uw - 40, 17.5, 13.5, 700);
  g.font = `700 ${tz}px ${MONO}`; const tt = fit(g, o.title, Uw - 40);
  plate(7, 7, g.measureText(tt).width + 29, 24);
  g.fillStyle = o.dot || '#c3cad8'; g.fillRect(12, 14, 9, 9);
  g.fillStyle = o.hot ? '#ffe0ec' : '#d9dfea'; g.fillText(tt, 28, 19);
  const ys = rowY(o);
  (o.rows || []).forEach((r, i) => {
    const y = ys[i], k0 = String(r[0]), v0 = String(r[1]), room = Uw - 26 - 8;
    /* key and value share the row: both at the big size when they fit, else both a little smaller (never under the old 13.5 / 14),
     * and only then the KEY loses letters (a number is never cut) */
    g.font = `500 16px ${MONO}`; const kw0 = g.measureText(k0).width; g.font = `600 16.5px ${MONO}`; const vw0 = g.measureText(v0).width;
    const q = Math.max(13.5 / 16, Math.min(1, room / Math.max(1, kw0 + vw0))), kf = 16 * q, vf = 16.5 * q;
    g.font = `600 ${vf}px ${MONO}`; const vt = fit(g, v0, room - 30), vw = g.measureText(vt).width;
    g.font = `500 ${kf}px ${MONO}`; const kt = fit(g, k0, room - vw), kw = g.measureText(kt).width;
    plate(8, y - 10, kw + 10, 20); plate(Uw - 18 - vw, y - 10, vw + 10, 20);
    g.font = `500 ${kf}px ${MONO}`; g.fillStyle = TONE.dim; g.fillText(kt, 13, y);
    g.font = `600 ${vf}px ${MONO}`; g.fillStyle = TONE[r[2] || ''] || TONE['']; g.textAlign = 'right'; g.fillText(vt, Uw - 13, y); g.textAlign = 'left';
  });
  if (o.band) {
    /* the funnel bar: filled to its share of the setups seen, the number written across it (dark on the pink, pink on the dark) */
    const bx = 9, by = Uh - 37, bw = Uw - 18, bh = 24, k = Math.max(0, Math.min(1, o.band.k)), fx = bx + bw * k, ty = by + bh / 2 + 0.5;
    rr(g, bx, by, bw, bh, 5); g.fillStyle = 'rgba(46,6,26,.92)'; g.fill(); g.lineWidth = 1.4; g.strokeStyle = '#ff4f9a'; g.stroke();
    g.save(); rr(g, bx, by, bw, bh, 5); g.clip(); g.fillStyle = '#ff3d8b'; g.fillRect(bx, by, bw * k, bh); g.restore();
    g.font = `700 ${fitSize(g, o.band.text, bw - 14, 14.5, 12, 700)}px ${MONO}`; const s = fit(g, o.band.text, bw - 14);
    g.save(); g.beginPath(); g.rect(bx, by, fx - bx, bh); g.clip(); g.fillStyle = '#1c0211'; g.fillText(s, bx + 7, ty); g.restore();
    g.save(); g.beginPath(); g.rect(fx, by, bx + bw - fx, bh); g.clip(); g.fillStyle = '#ffd3e4'; g.fillText(s, bx + 7, ty); g.restore();
  } else { g.fillStyle = o.bar || '#ff4f9a'; g.globalAlpha = 0.9; g.fillRect(Math.round(Uw * 0.38), Uh - 15, 34, 3.5); g.globalAlpha = 1; }
  return { back: B.c, front: F.c };
}
/** the header plate: a pink case chip, the feed's name, the subtitle line of real numbers, two outlined tags (PF, $/month) */
function drawHeader(D, f, lit, w, h, S) {
  if (!f && !lit) return null;
  const c = document.createElement('canvas'); c.width = Math.round(w * S); c.height = Math.round(h * S);
  const g = c.getContext('2d'); g.scale(S, S); g.textBaseline = 'middle';
  const big = h >= 46, fs = big ? 16 : 13, ss = big ? 10.5 : 8.6;
  let x = 0;
  const chip = f ? `${f.sessions} SESSIONS` : 'LIVE';
  g.font = `700 ${ss}px ${MONO}`; const cw = g.measureText(chip).width + 12;
  rr(g, 0.5, 2, cw, fs + 4, 3); g.fillStyle = '#ff2e7e'; g.fill(); g.fillStyle = '#16020a'; g.fillText(chip, 6.5, 2 + (fs + 4) / 2 + 0.5);
  x = cw + 8;
  g.font = `700 ${fs}px ${MONO}`; g.fillStyle = '#f2f4f8'; g.fillText(`${botName(D).toUpperCase()} · SETUP FEED`, x, 2 + (fs + 4) / 2 + 0.5);
  const sub = f ? `candidates ${f.seen} · killed ${f.kp == null ? '—' : f.kp.toFixed(1) + '%'} · taken ${f.taken == null ? '—' : f.taken}` : '';
  g.font = `500 ${ss}px ${MONO}`; g.fillStyle = '#9aa4b6'; g.fillText(fit(g, sub, w * 0.62), 1, h - ss * 0.8);
  if (lit) {   /* the tags at the right: PF and $/month of the live settings' newest backtest (edge.json) */
    const tags = [[`PF ${num(lit.pf) == null ? '—' : lit.pf.toFixed(2)}`, lit.pf >= 1 ? '#3fe6cf' : '#ff5ea3'], [`${(lit.usd_month < 0 ? '−' : '+')}$${Math.abs(Math.round(lit.usd_month || 0)).toLocaleString('en-US')}/MO`, lit.usd_month >= 0 ? '#3fe6cf' : '#ff5ea3']];
    let rx = w - 1; g.font = `700 ${ss}px ${MONO}`;
    for (let i = tags.length - 1; i >= 0; i--) {
      const [s, colr] = tags[i], tw = g.measureText(s).width + 12, ty = big ? 2 + (fs + 4) / 2 - (ss + 6) / 2 : h - ss * 0.8 - (ss + 6) / 2;
      rr(g, rx - tw, ty, tw, ss + 6, 3); g.strokeStyle = colr; g.lineWidth = 1.2; g.stroke(); g.fillStyle = 'rgba(0,0,0,.4)'; g.fill();
      g.fillStyle = colr; g.fillText(s, rx - tw + 6, ty + (ss + 6) / 2 + 0.5); rx -= tw + 5;
    }
  }
  return c;
}
