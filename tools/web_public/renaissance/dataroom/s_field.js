/* 05 Confidence (reference edit, 2.9-3.7 s: "CONFIDENCE FIELD · MONO" - a black and white field of tiny dots in a curved band, broad white
 * ridges running down it, a speckled cloud on the outer side, small boxed tags on leader lines, a dashed gate line, the frame flipping to
 * a negative and back).
 * REAL DATA: nq/payfan_paths.json = 64 of the 600 simulated futures of each account ($ profit after each of the next 60 sessions; end
 * state P passed / paid, A still alive, B blown) + nq/core.json (pass odds, first-payout odds, pass line, median pass date, runs).
 * Each path is a stream of dots flowing down the band: along = session (top = next session, bottom = session 60), across = $ toward the
 * account's line (more money = further left, outward). Passed evals stop on their pass line, so the passes pile up into the bright
 * ridges; blown ones sit on the floor (the dim ridge = the blown paths' own end level); ATLAS (funded) keeps climbing past its first-payout
 * line into the speckled cloud. A path's depth in its ridge = the session it passed on (z = path rank). The grain = more dots along the
 * same real paths. Tags = each account's odds from the run. Nothing is typed in: a missing file = "waiting for data".
 * Motion: the dots drift down their paths, the band breathes, the camera dollies in; 3.0-4.2 s the field flips to a negative and back.
 */
const MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace';
const LINE_FUNDED = 1350;   // MFFU's minimum first-payout line on a 25K funded (ren-live.js ATLAS_FIRST, owner 2026-11-23): only if the PC's account row is missing
const num = (x) => (typeof x === 'number' && Number.isFinite(x) ? x : null);
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const md = (s) => { const m = /(\d{4})-(\d{2})-(\d{2})/.exec(String(s || '')); return m ? `${MON[+m[2] - 1]} ${+m[3]}` : ''; };

export default {
  id: 'field', kicker: 'Accounts / Pass odds', title: 'Confidence', accent: 'white', reelAt: 2.5,
  hud(D) {
    const m = model(D), H = D.H;
    if (!m && D.held) return { caption: D.held, nums: [] };
    if (!m) return { caption: 'waiting for data: the nightly pass-odds run is not loaded yet.', nums: [] };
    const ev = m.lanes.filter((L) => !L.funded), main = ev[0] || null, f = m.lanes.find((L) => L.funded);
    const pc = (x) => (x == null ? '—' : Math.round(x) + '%');
    let cap = `Each dot stream is one simulated future, ${m.days} sessions ahead; streams that reach a white ridge pass.`;
    if (main && main.odds != null) cap += ` ${main.key} passes in ${pc(main.odds)} of ${main.n ? H.int(main.n) : 'its'} runs.`;
    else if (f && f.odds != null) cap += ` ${f.key} reaches its first payout in ${pc(f.odds)} of the runs.`;
    const nums = ev.slice(0, 2).map((L) => ({ v: pc(L.odds), k: keyOf(L) + ' pass odds', tone: L === main ? 'acc' : '' }));
    if (f) nums.push({ v: pc(f.odds), k: f.key.split(' ')[0].slice(0, 7) + ' payout', tone: main ? '' : 'acc' });
    return { caption: cap, nums: nums.slice(0, 3) };
  },
  build(ctx) {
    const { THREE, H, D, lite } = ctx;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(50, ctx.w / ctx.h, 0.1, 100);
    camera.position.set(0, 0, 10.2); scene.add(camera);
    const bloom = { strength: 0.75, radius: 0.38, threshold: 0.74 };
    const m = model(D), rnd = H.rng(505);
    const root = new THREE.Group(); scene.add(root);
    const hud = new THREE.Group(); camera.add(hud);
    let W = Math.max(1, ctx.w), Hh = Math.max(1, ctx.h), panel = 0.6, top = 40;
    const tanH = Math.tan((camera.fov / 2) * Math.PI / 180);
    const base = { cz: 10.2, rx: -0.42, rz: 0.1, px: -0.95, py: 1.45, s: 1, sx: 0.74 };
    const texs = [];

    /* shared uniforms: one bend for every layer (the band's curve, its slow meander, the outer side curling up at the camera) */
    const U = {
      uT: { value: 0 }, uRev: { value: 0 }, uPx: { value: ctx.renderer.getPixelRatio() }, uDist: { value: 10.2 },
      uBend: { value: new THREE.Vector4(0.62, 0.07, 7.0, 5.15) },      // curve (+ = the band drifts right going down, like the clip), meander amp, meander freq, band length
      uBend2: { value: new THREE.Vector4(-0.8, 0.85, 0.3, 2.7) },     // curl start x, curl height, z wave, band top
      uSprayX: { value: -99 }, uFold: { value: 0.55 },
    };
    const BEND = `uniform float uT; uniform vec4 uBend; uniform vec4 uBend2; uniform float uFold;
      vec3 bendP(vec3 c){ float a = c.y;
        float w = uBend.y * sin(a * uBend.z + uT * .32 + c.x * .55) + uBend.y * .45 * sin(a * uBend.z * 2.3 - uT * .21 + 1.7);
        float k = clamp((uBend2.x - c.x) / 1.6, 0., 1.);
        return vec3(c.x + uBend.x * a * a + w + uFold * k * a, uBend2.w - a * uBend.w, c.z + k * k * uBend2.y + uBend2.z * sin(a * 2.6 + .4)); }`;
    /* a dot's shape: thin bars in the ridges; in the outer cloud crisp squares, about half of them hollow (the clip's outlined specks) */
    const SPECK = `float speck(float sp, float ps, float h){ vec2 q = abs(gl_PointCoord - .5) * 2.; float e = max(q.x, q.y);
        if (sp < .22) { float wx = mix(.42, 1., smoothstep(.05, .35, sp)); return (1. - smoothstep(wx * .6, wx, q.x)) * (1. - smoothstep(.7, 1., q.y)); }
        float m = 1. - step(.97, e);
        if (h > .5 && ps > 3.2) m *= step(1. - 2.6 / ps, e) * 1.7;
        return m; }`;
    const bendJS = (x, a, z, t, out) => {
      const b = U.uBend.value, b2 = U.uBend2.value;
      const w = b.y * Math.sin(a * b.z + t * 0.32 + x * 0.55) + b.y * 0.45 * Math.sin(a * b.z * 2.3 - t * 0.21 + 1.7);
      const k = Math.min(1, Math.max(0, (b2.x - x) / 1.6));
      return out.set(x + b.x * a * a + w + U.uFold.value * k * a, b2.w - a * b.w, z + k * k * b2.y + b2.z * Math.sin(a * 2.6 + 0.4));
    };

    /* the black-and-white negative (3.0-4.2 s): a quad over the field panel that inverts what is under it, drawn last */
    const invMat = new THREE.ShaderMaterial({
      uniforms: { uK: { value: 0 }, uY0: { value: -0.2 } },
      vertexShader: 'uniform float uY0; void main(){ gl_Position = vec4(position.x, mix(uY0, 1., position.y * .5 + .5), 0., 1.); }',
      fragmentShader: 'uniform float uK; void main(){ gl_FragColor = vec4(vec3(uK), 1.); }',
      transparent: true, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
      blendSrc: THREE.OneMinusDstColorFactor, blendDst: THREE.OneMinusSrcColorFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    });
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), invMat); quad.frustumCulled = false; quad.renderOrder = 9000; quad.visible = false; scene.add(quad);

    /* ---- the field (only with the run's paths) */
    const tags = [], A = { lanes: [] };
    if (m) {
      layout(m);
      const days = m.days, rows = m.paths, tx = new Float32Array(days * rows);
      let row = 0;
      for (const L of m.lanes) {
        L.row0 = row;
        for (const it of L.sorted) { const y = it.p.y; for (let d = 0; d < days; d++) tx[row * days + d] = mapX(L, y[Math.min(d, y.length - 1)]); it.row = row++; }
      }
      const dtex = new THREE.DataTexture(tx, days, rows, THREE.RedFormat, THREE.FloatType);
      dtex.minFilter = dtex.magFilter = THREE.NearestFilter; dtex.needsUpdate = true; texs.push(dtex);
      const f = m.lanes.find((L) => L.funded); if (f) { U.uSprayX.value = f.rx - 0.05; U.uBend2.value.x = f.rx - 0.12; }

      /* streams: every path a line of square dots drifting down it (positions from the path texture in the vertex shader) */
      const per = lite ? 80 : 170, n = rows * per, sp = new Float32Array(n * 3), so = new Float32Array(n * 3);
      let k = 0;
      for (const L of m.lanes) for (const it of L.sorted) {
        const br = it.p.r === 'P' ? 0.5 : it.p.r === 'A' ? 0.3 : 0.2;
        for (let j = 0; j < per; j++, k++) {
          sp[k * 3] = it.row; sp[k * 3 + 1] = (j + rnd() * 0.9) / per; sp[k * 3 + 2] = rnd();
          so[k * 3] = it.rf * L.R + (rnd() - 0.5) * 0.016; so[k * 3 + 1] = it.rf * 0.5 + (rnd() - 0.5) * 0.05; so[k * 3 + 2] = br * (0.65 + 0.7 * rnd());
        }
      }
      const sg = new THREE.BufferGeometry();
      sg.setAttribute('position', new THREE.BufferAttribute(sp, 3)); sg.setAttribute('aO', new THREE.BufferAttribute(so, 3));
      const sMat = new THREE.ShaderMaterial({
        uniforms: Object.assign({ uTex: { value: dtex }, uGrid: { value: new THREE.Vector2(days, rows) }, uOp: { value: 1 } }, U),
        vertexShader: `attribute vec3 aO; uniform sampler2D uTex; uniform vec2 uGrid; uniform float uRev; uniform float uPx; uniform float uDist; uniform float uSprayX;
          varying float vA; varying float vSp; varying float vPs; varying float vH; ${BEND}
          void main(){ float u = fract(position.y + uT * (.008 + .016 * position.z));
            float d = u * (uGrid.x - 1.), i0 = floor(d), f = d - i0, i1 = min(i0 + 1., uGrid.x - 1.), v = (position.x + .5) / uGrid.y;
            float x0 = texture2D(uTex, vec2((i0 + .5) / uGrid.x, v)).r, x1 = texture2D(uTex, vec2((i1 + .5) / uGrid.x, v)).r;
            float x = mix(x0, x1, f), a = d / (uGrid.x - 1.);
            vec4 mv = modelViewMatrix * vec4(bendP(vec3(x + aO.x, a, aO.y)), 1.); gl_Position = projectionMatrix * mv;
            float spray = clamp((uSprayX - x) / 1.3, 0., 1.), jump = clamp(abs(x1 - x0) * 7., 0., 1.);
            float sz = .8 + 1.7 * position.z * position.z * position.z + 2.5 * spray * position.z + .5 * jump; vSp = spray;
            gl_PointSize = max(1., sz * uPx * uDist / max(.5, -mv.z)); vPs = gl_PointSize; vH = step(.42, fract(position.z * 7.31));
            float rev = 1. - smoothstep(uRev - .06, uRev, a), ends = smoothstep(0., .012, u) * (1. - smoothstep(.985, 1., u));
            vA = aO.z * rev * ends * (1. - .2 * spray); }`,
        fragmentShader: `uniform float uOp; varying float vA; varying float vSp; varying float vPs; varying float vH; ${SPECK}
          void main(){ gl_FragColor = vec4(1., 1., 1., vA * speck(vSp, vPs, vH) * uOp); }`,
        transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
      });
      const streams = new THREE.Points(sg, sMat); streams.frustumCulled = false; streams.renderOrder = 2; root.add(streams);

      /* grain: static dots scattered tight around the same real paths (wider in the cloud), twinkling */
      const ng = lite ? 7000 : 16000, gp = new Float32Array(ng * 3), ga = new Float32Array(ng * 2);
      const wt = m.lanes.map((L) => (L.funded ? 1.5 : /50k/i.test(L.key) ? 1.0 : 0.8)), wsum = wt.reduce((s, x) => s + x, 0);
      for (let i = 0; i < ng; i++) {
        let r = rnd() * wsum, li = 0; while (li < wt.length - 1 && r > wt[li]) { r -= wt[li]; li++; }
        const L = m.lanes[li], it = L.sorted[Math.floor(rnd() * L.sorted.length)], y = it.p.y;
        const a = rnd(), d = a * (days - 1), i0 = Math.floor(d), i1 = Math.min(days - 1, i0 + 1), fr = d - i0;
        const v = y[Math.min(i0, y.length - 1)] * (1 - fr) + y[Math.min(i1, y.length - 1)] * fr, x = mapX(L, v);
        const spray = Math.min(1, Math.max(0, (U.uSprayX.value - x) / 1.3)), sig = 0.022 + 0.3 * spray * (0.4 + a);
        gp[i * 3] = x + it.rf * L.R + (rnd() + rnd() + rnd() - 1.5) * sig; gp[i * 3 + 1] = a; gp[i * 3 + 2] = it.rf * 0.5 + (rnd() - 0.5) * (0.25 + 0.6 * spray);
        ga[i * 2] = rnd(); ga[i * 2 + 1] = (0.07 + 0.16 * rnd()) * (it.p.r === 'P' ? 1 : 0.7);
      }
      const gg = new THREE.BufferGeometry();
      gg.setAttribute('position', new THREE.BufferAttribute(gp, 3)); gg.setAttribute('aS', new THREE.BufferAttribute(ga, 2));
      const gMat = new THREE.ShaderMaterial({
        uniforms: Object.assign({ uOp: { value: 1 } }, U),
        vertexShader: `attribute vec2 aS; uniform float uRev; uniform float uPx; uniform float uDist; uniform float uSprayX; varying float vA; varying float vSp; varying float vPs; varying float vH; ${BEND}
          void main(){ vec4 mv = modelViewMatrix * vec4(bendP(position), 1.); gl_Position = projectionMatrix * mv;
            float spray = clamp((uSprayX - position.x) / 1.3, 0., 1.);
            gl_PointSize = max(1., (.8 + 1.3 * aS.x * aS.x * aS.x + 2.3 * spray * aS.x) * uPx * uDist / max(.5, -mv.z)); vSp = spray;
            vPs = gl_PointSize; vH = step(.45, fract(aS.x * 13.7));
            float tw = .62 + .38 * sin(uT * (.8 + 2.4 * aS.x) + aS.x * 61.);
            vA = aS.y * tw * (1. - smoothstep(uRev - .06, uRev, position.y)) * (1. + .45 * spray); }`,
        fragmentShader: `uniform float uOp; varying float vA; varying float vSp; varying float vPs; varying float vH; ${SPECK}
          void main(){ gl_FragColor = vec4(1., 1., 1., vA * speck(vSp, vPs, vH) * uOp); }`,
        transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
      });
      const grain = new THREE.Points(gg, gMat); grain.frustumCulled = false; grain.renderOrder = 1; root.add(grain);

      /* haze: the middle 80% of ALL the account's runs (core.json fan p10 / p50 / p90 per session), fine dim grain = the band's grey sheet.
       * Sampled only inside p10..p90 (denser near the median), so the grey shows where 8 of 10 futures sit, session by session. */
      const fl = m.lanes.filter((L) => L.fan);
      if (fl.length) {
        const nh = lite ? 11000 : 26000, hp = new Float32Array(nh * 3), ha = new Float32Array(nh * 2);
        const hw = fl.map((L) => (L.funded ? 1.35 : /50k/i.test(L.key) ? 1.0 : 0.8)), hs = hw.reduce((s, x) => s + x, 0), Z = 1.2816;
        const at = (arr, d) => { const n = arr.length, i0 = Math.min(n - 1, Math.floor(d)), i1 = Math.min(n - 1, i0 + 1), f = d - Math.floor(d); return arr[i0] * (1 - f) + arr[i1] * f; };
        for (let i = 0; i < nh; i++) {
          let r = rnd() * hs, li = 0; while (li < hw.length - 1 && r > hw[li]) { r -= hw[li]; li++; }
          const L = fl[li], F = L.fan, a = rnd(), d = a * (F.p50.length - 1);
          let z = 0; for (let k = 0; k < 4; k++) { z = (rnd() * 2 - 1) * Z; if (rnd() < Math.exp(-z * z / 2)) break; }
          const p50 = at(F.p50, d), v = z >= 0 ? p50 + (z / Z) * (at(F.p90, d) - p50) : p50 + (z / Z) * (p50 - at(F.p10, d));
          hp[i * 3] = mapX(L, v) + (rnd() - 0.5) * 0.035; hp[i * 3 + 1] = a; hp[i * 3 + 2] = (rnd() - 0.5) * 0.4;
          ha[i * 2] = rnd(); ha[i * 2 + 1] = 0.05 + 0.09 * rnd();
        }
        const hg = new THREE.BufferGeometry();
        hg.setAttribute('position', new THREE.BufferAttribute(hp, 3)); hg.setAttribute('aS', new THREE.BufferAttribute(ha, 2));
        const hMat = new THREE.ShaderMaterial({
          uniforms: Object.assign({ uOp: { value: 1 } }, U),
          vertexShader: `attribute vec2 aS; uniform float uRev; uniform float uPx; uniform float uDist; varying float vA; ${BEND}
            void main(){ vec4 mv = modelViewMatrix * vec4(bendP(position), 1.); gl_Position = projectionMatrix * mv;
              gl_PointSize = max(1., (.85 + .9 * aS.x) * uPx * uDist / max(.5, -mv.z));
              float tw = .72 + .28 * sin(uT * (1.1 + 2. * aS.x) + aS.x * 37.);
              vA = aS.y * tw * (1. - smoothstep(uRev - .06, uRev, position.y)); }`,
          fragmentShader: `uniform float uOp; varying float vA;
            void main(){ vec2 q = abs(gl_PointCoord - .5) * 2.; if (max(q.x, q.y) > .92) discard; gl_FragColor = vec4(1., 1., 1., vA * uOp); }`,
          transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
        });
        const haze = new THREE.Points(hg, hMat); haze.frustumCulled = false; haze.renderOrder = 1; root.add(haze);
      }

      /* the ridges: each account's line (pass line, or ATLAS's first-payout line) as a broad soft white band under its piled-up passes,
       * the blown paths' floor as a dim one; thin black cuts on the ridge edges (the reference's dark seams) */
      const glow = [], cuts = [];
      for (const L of m.lanes) {
        glow.push({ x: L.rx, w: L.R + 0.07, op: L.funded ? 0.34 : 0.56, a0: 0, a1: 1 });
        if (L.nP >= 4) cuts.push({ x: L.rx + (-0.5 + (L.nP - 1) / 2 / Math.max(1, L.ps.length - 1)) * L.R, w: 0.016, op: 0.7, a0: 0.04, a1: 1 });
        if (!L.funded && L.floor != null) glow.push({ x: L.rx + L.w, w: 0.09, op: 0.1, a0: 0, a1: 1 });
        for (const s of [-1, 1]) cuts.push({ x: L.rx + s * (L.R / 2 + 0.045), w: 0.03, op: 0.9, a0: 0, a1: 1 });
      }
      const stripMat = (black) => new THREE.ShaderMaterial({
        uniforms: Object.assign({}, U),
        vertexShader: `attribute float aSide; attribute float aOp; varying float vS; varying float vO; varying float vA; ${BEND}
          void main(){ vS = aSide; vO = aOp; vA = position.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(bendP(position), 1.); }`,
        fragmentShader: `uniform float uRev; uniform float uT; varying float vS; varying float vO; varying float vA;
          void main(){ float e = ${black ? '1. - smoothstep(.55, 1., abs(vS))' : '(1. - smoothstep(.62, 1., abs(vS))) * (.8 + .2 * (1. - abs(vS))) * (.55 + .95 * pow(.5 + .5 * sin(vA * 11. - uT * .85 + vO * 17. + vS * .9), 4.))'};
            float a = vO * e * smoothstep(0., .05, vA) * (1. - smoothstep(.95, 1., vA)) * (1. - smoothstep(uRev - .06, uRev, vA));
            gl_FragColor = vec4(vec3(${black ? '0.' : '1.'}), a); }`,
        transparent: true, depthWrite: false, depthTest: false, side: THREE.DoubleSide, blending: black ? THREE.NormalBlending : THREE.AdditiveBlending,
      });
      const ridge = new THREE.Mesh(strips(THREE, glow, 90), stripMat(false)); ridge.frustumCulled = false; ridge.renderOrder = 0; root.add(ridge);
      const seam = new THREE.Mesh(strips(THREE, cuts, 90), stripMat(true)); seam.frustumCulled = false; seam.renderOrder = 3; root.add(seam);
      A.lanes = m.lanes;
    }

    /* ---- the HUD layer (screen-locked, on a group in front of the camera; inverts with the panel like the reference) */
    const k1 = () => (2 * tanH) / Hh;                                     // camera units per screen px at depth 1
    const cam = (px, py, out) => out.set(((px / W) * 2 - 1) * tanH * camera.aspect, (1 - (py / Hh) * 2) * tanH, -1);
    const mkSprite = (t, ro = 1000) => {
      texs.push(t.tex);
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t.tex, transparent: true, depthTest: false, depthWrite: false, opacity: 0 }));
      s.renderOrder = ro; s.userData = t; hud.add(s); return s;
    };
    const place = (s, px, py, op) => { cam(px, py, s.position); const q = k1(); s.scale.set(s.userData.w * q, s.userData.h * q, 1); s.material.opacity = op; };
    const LN = 160, lpos = new Float32Array(LN * 6), lg = new THREE.BufferGeometry();
    lg.setAttribute('position', new THREE.BufferAttribute(lpos, 3));
    const lines = new THREE.LineSegments(lg, new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.8, depthTest: false, depthWrite: false }));
    lines.frustumCulled = false; lines.renderOrder = 999; hud.add(lines);
    let nl = 0; const seg = (x0, y0, x1, y1) => { if (nl >= LN) return; const o = nl * 6; cam(x0, y0, _a); cam(x1, y1, _b); lpos[o] = _a.x; lpos[o + 1] = _a.y; lpos[o + 2] = -1; lpos[o + 3] = _b.x; lpos[o + 4] = _b.y; lpos[o + 5] = -1; nl++; };
    const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _w = new THREE.Vector3(), _p = new THREE.Vector3();
    const toPx = (x, a, z, t, out) => { bendJS(x, a, z, t, _w); root.localToWorld(_w); _p.copy(_w).project(camera); out.x = (_p.x + 1) / 2 * W; out.y = (1 - _p.y) / 2 * Hh; return out; };

    const WHITE = { bg: '#dcdcdc', fg: '#050505', sub: '#3a3a3a', weight: 700, px: 10, pad: 4 };
    const DIM = { bg: 'rgba(0,0,0,.86)', fg: '#bdbdbd', weight: 500, px: 8.5, pad: 2 };
    const DARK = { bg: 'rgba(0,0,0,.93)', border: 'rgba(235,235,235,.8)', fg: '#f2f2f2', sub: '#9a9a9a', weight: 600, px: 9.5, pad: 4, sq: true };
    let header = null;
    if (m) {
      const main = m.lanes.find((L) => !L.funded) || m.lanes[0];
      /* lane tags: white box (name + odds) on a leader line to its ridge, a dim count above it */
      m.lanes.forEach((L, i) => {
        if (L.odds == null) return;
        const word = L.funded ? '1ST PAYOUT' : 'PASS';
        const box = mkSprite(tagTex(THREE, [`→ ${(L.funded ? L.key.split(' ')[0] : L.key).toUpperCase()} · ${word} ${Math.round(L.odds)}%`], WHITE));
        tags.push({ L, box, a: L.funded ? 0.84 : L === main ? 0.42 : 0.64, side: 1, i, x: 0, y: 0 });
      });
      /* today: corner brackets on the main account's start, a dark two-line card */
      if (main && main.start != null) {
        const togo = main.line - main.start;
        A.today = { L: main, card: mkSprite(tagTex(THREE, [`${main.funded ? 'ATLAS' : main.key.toUpperCase()} · TODAY`, 'every path starts here'], DARK)) };   // no $ in a film (owner 12-18)
      }
      /* the gate: a dashed line across at the session half the passes had come by, a white box on it */
      if (main && main.med != null && main.medDate) {
        A.gate = { L: main, a: Math.min(1, Math.max(0, (main.med - 1) / Math.max(1, m.days - 1))),
          box: mkSprite(tagTex(THREE, [`MEDIAN PASS · ${md(main.medDate).toUpperCase()}`], WHITE)),
          up: mkSprite(tagTex(THREE, [`half the passes by session ${Math.round(main.med)}`], DIM)) };
      }
      /* the axis: sessions ahead, ticks on the band's spine */
      A.axis = [1, 10, 20, 30, 40, 50, 60].filter((s) => s <= m.days).map((s) => ({ s, a: (s - 1) / Math.max(1, m.days - 1), sp: mkSprite(tagTex(THREE, [String(s)], DIM)) }));
      A.axisT = mkSprite(tagTex(THREE, ['SESSIONS AHEAD'], DIM));
    }
    const mkHeader = () => {
      if (header) { hud.remove(header); header.material.dispose(); header.userData.tex.dispose(); texs.splice(texs.indexOf(header.userData.tex), 1); }
      header = mkSprite(headTex(THREE, m, Math.min(W - 32, 560), H, !!D.held), 1001);
    };
    mkHeader();

    const P = { x: 0, y: 0 }, Q = { x: 0, y: 0 };
    function placeHud(t) {
      nl = 0;
      const bot = panel * Hh - 6, wide = W / Hh > 1.05, fade = (d) => H.smooth(d, d + 0.35, t);
      let right = W - 44, left = 10;
      if (wide && m) {
        const Lr = A.lanes[A.lanes.length - 1], Lf = A.lanes[0]; let mx = 0, mn = W;
        for (const a of [0, 0.5, 1]) { toPx(Lr.rx + (Lr.w || 0.3) + 0.15, a, 0, t, Q); mx = Math.max(mx, Q.x); toPx(Lf.rx - (Lf.spray || 0.4), a, 0, t, Q); mn = Math.min(mn, Q.x); }
        right = Math.min(W - 44, mx + 190); left = Math.max(10, mn - 30);
      }
      place(header, (wide ? Math.max(16, right + 9 - header.userData.w) : 16) + header.userData.w / 2, top + header.userData.h / 2, 0.95 * fade(0.2));
      if (!m) { lg.setDrawRange(0, 0); return; }
      const spineX = (A.lanes[0].rx + A.lanes[A.lanes.length - 1].rx) / 2;
      /* axis: labels on a straight rule at the right, at each session's height on the band */
      if (A.axis) {
        let y0 = null, y1 = null;
        for (const x of A.axis) {
          toPx(spineX, x.a, 0, t, P); const y = Math.min(bot - 16, Math.max(top + 18, P.y));
          place(x.sp, right - x.sp.userData.w / 2, y, 0.9 * fade(0.5)); if (fade(0.5) > 0.01) seg(right + 3, y, right + 9, y);
          y0 = y0 == null ? y : Math.min(y0, y); y1 = y1 == null ? y : Math.max(y1, y);
        }
        place(A.axisT, right + 9 - A.axisT.userData.w / 2, y1 + 14, 0.8 * fade(0.5));
        if (y0 != null && fade(0.5) > 0.01) seg(right + 9, y0, right + 9, y1);
      }
      /* lane tags (kept clear of the axis column and of each other, top to bottom) */
      let gy = null;
      if (A.gate) { toPx(A.gate.L.rx, A.gate.a, 0, t, P); gy = Math.min(bot - 20, Math.max(top + 30, P.y)); }
      const order = tags.slice().sort((p, q) => p.a - q.a);
      let lastB = gy == null ? top + 30 : gy + 22;
      for (const g of order) {
        toPx(g.L.rx, g.a, 0, t, P); g.px = P.x; g.py = P.y;
        const bw = g.box.userData.w, bh = g.box.userData.h;
        g.x = Math.max(8 + bw / 2, Math.min(right - 30 - bw / 2, P.x + 30 + bw / 2));
        g.y = Math.min(bot - 8 - bh / 2, Math.max(lastB + 8 + bh / 2, P.y - 26));
        lastB = g.y + bh / 2;
      }
      for (const g of tags) {
        const op = fade(1.0 + g.i * 0.18), bw = g.box.userData.w;
        place(g.box, g.x, g.y, op);
        if (op > 0.01) {
          const ex = g.px < g.x ? g.x - bw / 2 : g.x + bw / 2;
          seg(g.px, g.py, ex, g.y); square(g.px, g.py, 2.2);
        }
      }
      /* today card (below the gate line, on the outer side) + brackets on today's $ at session 1 */
      if (A.today) {
        const L = A.today.L, op = fade(0.8);
        toPx(mapX(L, L.start), 0.005, 0, t, P);
        const c = A.today.card, cw = c.userData.w, ch = c.userData.h;
        const cx = Math.max(left + cw / 2, Math.min(right - 30 - cw / 2, P.x - 44 - cw / 2));
        const cy = Math.min(bot - ch, Math.max(top + 36, (gy == null ? P.y : gy) + 30 + ch / 2));
        place(c, cx, cy, op);
        if (op > 0.01) {
          brackets(P.x, P.y, 8);
          if (cx + cw / 2 < P.x - 10) seg(cx + cw / 2, cy, P.x - 9, P.y + 4); else seg(cx + cw * 0.3, cy - ch / 2, P.x - 3, P.y + 9);
        }
      }
      /* gate */
      if (A.gate) {
        const op = fade(1.3), y = gy;
        const b = A.gate.box, bw = b.userData.w;
        const bx = Math.max(8 + bw / 2, right - 12 - bw / 2);
        place(b, bx, y, op); place(A.gate.up, bx + bw / 2 - A.gate.up.userData.w / 2, y + b.userData.h / 2 + A.gate.up.userData.h / 2 + 2, 0.9 * op);
        if (op > 0.01) for (let x = left; x < right - 2; x += 9) { if (x > bx - bw / 2 - 6 && x < bx + bw / 2 + 2) continue; seg(x, y, Math.min(x + 4.5, right - 2), y); }
      }
      lpos.fill(0, nl * 6); lg.attributes.position.needsUpdate = true; lg.setDrawRange(0, nl * 2);
    }
    function square(x, y, r) { seg(x - r, y - r, x + r, y - r); seg(x + r, y - r, x + r, y + r); seg(x + r, y + r, x - r, y + r); seg(x - r, y + r, x - r, y - r); }
    function brackets(x, y, r) {
      const q = r * 0.45;
      for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { seg(x + sx * r, y + sy * r, x + sx * (r - q), y + sy * r); seg(x + sx * r, y + sy * r, x + sx * r, y + sy * (r - q)); }
    }

    return {
      scene, camera, bloom,
      resize(w, h) {
        W = Math.max(1, w); Hh = Math.max(1, h); U.uPx.value = ctx.renderer.getPixelRatio();
        const wide = w / h > 1.05;
        Object.assign(base, wide ? { cz: 10.2, rx: -0.44, rz: 0.12, px: 0.42, py: 1.25, s: 1.14, sx: 2.05 } : { cz: 10.2, rx: -0.42, rz: 0.1, px: -0.95, py: 1.45, s: 1, sx: 0.74 });
        panel = wide ? 0.68 : 0.6;
        try { const tb = ctx.section.ownerDocument.querySelector('.dr-top'); top = Math.max(40, tb ? Math.round(tb.getBoundingClientRect().bottom) + 4 : 40); } catch (e) { top = 40; }
        root.position.set(base.px, base.py, 0); root.scale.set(base.s * base.sx, base.s, base.s);
        invMat.uniforms.uY0.value = 1 - 2 * panel;
        mkHeader();
      },
      dispose() { for (const t of texs) t.dispose(); },
      update(t) {
        U.uT.value = t;
        U.uRev.value = H.easeOut(t / 1.8) * 1.08;
        const inv = H.smooth(2.97, 3.05, t) * (1 - H.smooth(4.12, 4.2, t));
        invMat.uniforms.uK.value = inv; quad.visible = inv > 0.002;
        bloom.strength = 0.75 * (1 - inv);
        camera.position.set(0.16 * Math.sin(t * 0.21), 0.07 * Math.sin(t * 0.17 + 1), base.cz - 0.6 * H.easeInOut(t / 8));
        camera.lookAt(0, 0, 0);
        root.rotation.set(base.rx + 0.025 * Math.sin(t * 0.23), 0.07 * Math.sin(t * 0.13 + 0.6), base.rz);
        camera.updateMatrixWorld(); root.updateMatrixWorld();
        placeHud(t);
      },
    };
  },
};

/* ------------------------------------------------------------------------------------------------ data */
function keyOf(L) {
  if (/50k/i.test(L.key)) return '50K';
  const h = /#\d+/.exec(L.key); return h ? h[0] : L.key.slice(0, 6);
}
/** the run's fan (p10 / p50 / p90 per session, all runs) when complete, else null */
function fanOk(f) {
  if (!f) return null;
  const ok = (a) => Array.isArray(a) && a.length > 1 && a.every((v) => num(v) != null);
  return ok(f.p10) && ok(f.p50) && ok(f.p90) && f.p10.length === f.p50.length && f.p90.length === f.p50.length ? f : null;
}
/** the run: one lane per account (ATLAS first = the outer cloud, then Builder 50K, then the rest), paths ranked by the session they passed */
function model(D) {
  const src = D && D.paths && D.paths.accounts;
  if (!src || typeof src !== 'object') return null;
  const mcA = D.mc && Array.isArray(D.mc.accounts) ? D.mc.accounts : [];
  const liveF = (D.accounts || []).find((a) => a && a.kind === 'funded' && num(+a.goal) && +a.goal > 0);
  const lanes = [];
  for (const key of Object.keys(src)) {
    if (D.H.hidden(key)) continue;
    const ps = (Array.isArray(src[key]) ? src[key] : []).filter((p) => p && Array.isArray(p.y) && p.y.length > 1 && p.y.every((v) => num(v) != null));
    if (ps.length < 2) continue;
    const mc = mcA.find((a) => a && (a.paths_key || a.name) === key) || null;
    const funded = mc ? mc.stage === 'funded' : /atlas/i.test(key);
    const last = (p) => p.y[p.y.length - 1], Pp = ps.filter((p) => p.r === 'P'), B = ps.filter((p) => p.r === 'B');
    const line = funded ? (liveF ? +liveF.goal : LINE_FUNDED) : mc && num(mc.pass_line) != null ? mc.pass_line : Pp.length ? Math.max(...Pp.map(last)) : null;
    if (line == null) continue;
    let lo = Infinity, hi = -Infinity; for (const p of ps) for (const v of p.y) { if (v < lo) lo = v; if (v > hi) hi = v; }
    const L = { key, funded, ps, line, lo, hi, floor: B.length ? Math.min(...B.map(last)) : null,
      odds: mc ? num(funded ? mc.first_odds : mc.pass_odds) : null, n: mc ? num(mc.n) : null, start: mc ? num(mc.start) : null,
      med: mc ? num(funded ? mc.first_median : mc.pass_median) : null, medDate: mc ? (funded ? mc.first_median_date : mc.pass_median_date) : null,
      nP: Pp.length, nB: B.length, fan: fanOk(mc && mc.fan) };
    /* rank: passes by the session they reached the line, then still-alive by end $, then blown */
    const kk = (p) => { const d = p.y.findIndex((v) => v >= line - 0.5); return p.r === 'P' ? (d < 0 ? 900 : d) : p.r === 'A' ? 1000 + (line - last(p)) / (Math.abs(line) + Math.abs(lo) + 1) : 2000 + p.y.indexOf(last(p)) / 100; };
    L.sorted = ps.map((p) => ({ p, k: kk(p) })).sort((a, b) => a.k - b.k).map((it, i, arr) => ({ p: it.p, rf: arr.length > 1 ? i / (arr.length - 1) - 0.5 : 0 }));
    lanes.push(L);
  }
  if (!lanes.length) return null;
  const rk = (L) => (L.funded ? 0 : /50k/i.test(L.key) ? 1 : 2);
  lanes.sort((a, b) => rk(a) - rk(b));
  const days = Math.max(...lanes.map((L) => Math.max(...L.ps.map((p) => p.y.length))));
  const runs = lanes.every((L) => L.n) ? lanes.reduce((s, L) => s + L.n, 0) : null;
  const built = (D.paths && D.paths.built) || (D.mc && D.mc.made) || '';
  return { lanes, days, runs, paths: lanes.reduce((s, L) => s + L.ps.length, 0), made: md(built), total: D.mc ? num(D.mc.total) : null };
}
/** across positions: ridge centres left to right (the funded cloud spreads outward = left of its line) */
function layout(m) {
  let x = 0;
  for (const L of m.lanes) {
    L.R = L.funded ? 0.22 : /50k/i.test(L.key) ? 0.34 : 0.27;
    if (L.funded) { L.rx = x; L.wb = 0.32; L.spray = 1.6; L.S = Math.max(300, (L.hi - L.line) / 2.3); x += L.wb + 0.12 + 0.14; }
    else { L.w = /50k/i.test(L.key) ? 0.4 : 0.32; L.rx = x; x += L.w + 0.1 + 0.22; }
  }
  const sh = (m.lanes[0].funded ? 0.05 : -0.55) - m.lanes[0].rx;   // the first ridge a touch right of centre; the cloud fills the left
  for (const L of m.lanes) L.rx += sh;
}
function mapX(L, y) {
  const lo = L.floor != null ? L.floor : L.lo, span = Math.max(1, L.line - lo);
  if (L.funded) return y >= L.line ? L.rx - L.spray * (1 - Math.exp(-(y - L.line) / L.S)) : L.rx + Math.min(1.15, (L.line - y) / span) * L.wb;
  if (y >= L.line) return L.rx - Math.min(0.06, ((y - L.line) / span) * L.w);
  return L.rx + ((L.line - y) / span) * L.w;
}

/* ------------------------------------------------------------------------------------------------ drawing helpers */
/** flat strips in chart space (x across, y = along 0..1, z): [{x, w, op, a0, a1}] -> one indexed geometry with aSide / aOp */
function strips(THREE, list, N) {
  const nv = list.length * (N + 1) * 2, pos = new Float32Array(nv * 3), side = new Float32Array(nv), op = new Float32Array(nv), idx = [];
  let v = 0;
  for (const s of list) {
    const b = v;
    for (let i = 0; i <= N; i++) {
      const a = s.a0 + ((s.a1 - s.a0) * i) / N;
      for (const sg of [-1, 1]) { pos[v * 3] = s.x + (sg * s.w) / 2; pos[v * 3 + 1] = a; pos[v * 3 + 2] = s.z || 0; side[v] = sg; op[v] = s.op; v++; }
    }
    for (let i = 0; i < N; i++) { const q = b + i * 2; idx.push(q, q + 1, q + 2, q + 1, q + 3, q + 2); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aSide', new THREE.BufferAttribute(side, 1)); g.setAttribute('aOp', new THREE.BufferAttribute(op, 1));
  g.setIndex(idx); return g;
}
/** a tag: mono text, optional filled box / border / square bullet; drawn at 2x, returns { tex, w, h } in screen px */
function tagTex(THREE, lines, st) {
  const S = 2, px = st.px || 10, pad = st.pad == null ? 4 : st.pad, c = document.createElement('canvas'), g = c.getContext('2d');
  const font = (i) => `${i ? 500 : st.weight || 600} ${(i ? px * 0.88 : px) * S}px ${MONO}`;
  let wm = 0; lines.forEach((s, i) => { g.font = font(i); wm = Math.max(wm, g.measureText(s).width); });
  const bul = st.sq ? px * 0.95 * S : 0, lh = px * 1.32 * S;
  c.width = Math.ceil(wm + bul + pad * 2 * S); c.height = Math.ceil(lh * lines.length + pad * 1.4 * S);
  if (st.bg) { g.fillStyle = st.bg; g.fillRect(0, 0, c.width, c.height); }
  if (st.border) { g.strokeStyle = st.border; g.lineWidth = S; g.strokeRect(S / 2, S / 2, c.width - S, c.height - S); }
  g.textBaseline = 'middle';
  lines.forEach((s, i) => { g.font = font(i); g.fillStyle = i ? st.sub || st.fg : st.fg; g.fillText(s, pad * S + (i ? bul : bul), pad * 0.7 * S + lh * (i + 0.5) + S * 0.5); });
  if (st.sq) { const q = px * 0.42 * S; g.fillStyle = st.fg; g.fillRect(pad * S, pad * 0.7 * S + lh * 0.5 - q / 2, q, q); }
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.minFilter = THREE.LinearFilter; tex.generateMipmaps = false;
  return { tex, w: c.width / S, h: c.height / S };
}
/** the panel's header strip (the reference's "/ CONFIDENCE FIELD · MONO" row): title left, the run's own numbers right */
function headTex(THREE, m, wpx, H, held) {
  const S = 2, hpx = 24, c = document.createElement('canvas'), g = c.getContext('2d');
  c.width = Math.round(wpx * S); c.height = hpx * S; g.scale(S, S); g.textBaseline = 'middle';
  g.fillStyle = 'rgba(255,255,255,.22)'; g.fillRect(0, hpx - 1, wpx, 1);
  g.font = `600 9.5px ${MONO}`; g.fillStyle = '#f2f2f2'; g.fillText('/ CONFIDENCE FIELD · MONO', 0, 9);
  const cols = m ? [['runs', m.runs ? H.int(m.runs) : '—'], ['paths', String(m.paths)], ['horizon', `${m.days} sess`], ['run', m.made || '—']] : [['status', held ? 'on hold' : 'waiting for data']];
  let x = wpx; g.textAlign = 'right';
  for (let i = cols.length - 1; i >= 0; i--) {
    const [k, v] = cols[i];
    g.font = `500 6.5px ${MONO}`; g.fillStyle = '#8a8a8a'; g.fillText(k, x, 5);
    g.font = `600 9px ${MONO}`; g.fillStyle = '#e8e8e8'; g.fillText(v, x, 15);
    g.font = `600 9px ${MONO}`; x -= Math.max(g.measureText(v).width, 30) + 12;
    if (x < 150) break;
  }
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.minFilter = THREE.LinearFilter; tex.generateMipmaps = false;
  return { tex, w: wpx, h: hpx };
}
