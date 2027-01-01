/* Hub 06 · Gamma field (day-1219-hubs). Dealer gamma (GEX, SqueezeMetrics free file) over the last 250 days (nq/hubs/gamma.json, built
 * nightly by tools/hubs/gamma_build.py from data/GEX_1d.csv) as a living surface: oldest day at the back, today at the front. Its height is
 * that day's gamma; where gamma is positive the field is calm glass (dealers damp moves), where it turns negative it is a storm of chop
 * with bright crests (dealers chase moves). A glass sheet is the zero line. Today is a pulse that ripples out from the front edge. Above the
 * right edge floats the dark-pool index (DIX) as a ribbon of beads. Market data only, never an account. Focal point: today's pulse.
 * day-1220-hubs-liquidity (owner 12-20 "make each one look better with more information"): the flip line (zero gamma) is a cliff edge at
 * the front with how far today sits above / below it and how often a reading like today's flipped within a week; the run of days in
 * today's regime glows (the streak); the sheet says in plain words what dealers do today, the next-day NQ range after similar readings
 * (gamma.json next_range, NQ futures bars) and the dark-pool index 5-day vs 20-day average (gamma.json dix). */
import { boot, json, put, H, THREE } from './hubs.js?v=13';
import { studio, Grade, backdrop, mirror, RIPPLE } from './film.js?v=1';

const W = 7.5, D = 20;               // field width (x) and depth (z: days)

/* the plain facts under the reading (DOM text only, never markup from the file) */
function facts(g, L) {
  const card = document.querySelector('.hub-card'), anchor = card && (card.querySelector('.hub-scrub') || card.querySelector('.hub-stats'));
  if (!card || card.querySelector('.gm-facts')) return;
  const ul = document.createElement('ul'); ul.className = 'gm-facts';
  const row = (k, big, rest, warn) => { const li = document.createElement('li'); if (warn) li.className = 'is-warn'; const a = document.createElement('span'); a.textContent = k;
    const p = document.createElement('p'), b = document.createElement('b'); b.textContent = big; p.append(b, document.createTextNode(rest)); li.append(a, p); ul.appendChild(li); };
  const nr = g.next_range, fl = g.flip, st = g.streak, dx = g.dix, pos = L[1] >= 0;
  if (nr) row('Next day', H.int(nr.lo) + '–' + H.int(nr.hi) + ' pts', 'NQ\u2019s usual range after ' + H.int(nr.n) + ' similar days (typical day ' + H.int(nr.all_mid) + ')');
  else row('Next day', '—', 'no NQ futures bars to compare yet');
  if (fl) row('Flip line', H.pts(Math.abs(L[1]), 1) + ' bn ' + (pos ? 'above' : 'below'),
    fl.week != null ? 'zero; flipped within a week ' + Math.round(fl.week * 100) + '% of similar days' : 'zero: below it dealers chase moves', !pos || (fl.week != null && fl.week >= 0.25));
  if (st) row('Streak', st.days + (st.days === 1 ? ' day' : ' days'), st.sign + ' in a row' + (st.days === 1 ? ' (it just flipped)' : ''));
  if (dx) row('Dark pools', H.pts(dx.d5 * 100, 1) + '% vs ' + H.pts(dx.d20 * 100, 1) + '%', '5 vs 20-day buying: ' + (dx.d5 > dx.d20 + 0.005 ? 'more than usual' : dx.d5 < dx.d20 - 0.005 ? 'less than usual' : 'normal'));
  else row('Dark pools', '—', 'the gamma file carries no dark-pool index');
  if (anchor) card.insertBefore(ul, anchor); else card.appendChild(ul);
  document.body.classList.add('has-facts');
}

const hub = {
  id: 'gamma', still: 8, clear: 0x010302,
  bloom: { strength: 0 },
  orbit: { yaw: 0.42, pitch: 0.58, dist: 27, minPitch: 0.08, maxPitch: 1.3, drift: 0.09 },
  scout: { match: /^NQ WEEK/, prefer: /2% down day/i },
  oneK: 'For NQ',
  one({ g, rows }) {                                        // team-1225: one sentence on NQ; the rest is in the facts under More
    const nr = g.next_range, d = (g.streak && g.streak.days) || 0, up = rows[rows.length - 1][1] >= 0;
    return (up ? 'Expect calmer swings. Dealers buy dips and sell rallies' : 'Expect bigger swings. Dealers chase the move') + (d > 1 ? ', ' + d + ' days running' : '')
      + (nr ? '; a day like this usually covers ' + H.int(nr.lo) + ' to ' + H.int(nr.hi) + ' points.' : '.');
  },
  async data() {
    const g = await json('../../nq/hubs/gamma.json');
    const rows = (g.rows || []).filter((r) => r && isFinite(r[1]) && isFinite(r[2]));
    if (rows.length < 20) throw new Error('nq/hubs/gamma.json has too few days');
    return { g, rows };
  },
  text({ g, rows }) {
    const L = rows[rows.length - 1], pos = L[1] >= 0;
    const age = Math.floor((Date.now() - Date.parse(L[0])) / 864e5);
    put('span', H.md(L[0]));
    if (age > 4) { const k = document.querySelector('.hub-kick'); if (k) { const o = document.createElement('span'); o.className = 'gm-old'; o.textContent = ' · ' + age + ' days old'; k.appendChild(o); } }
    facts(g, L);
    put('big', (L[1] >= 0 ? '+' : '') + H.pts(L[1], 1) + ' bn');
    put('cap', ((g.regime && g.regime.say) || (L[1] >= 0 ? 'Dealers calm moves down' : 'Dealers make moves bigger')) + '. Today reads higher than ' + Math.round(100 * rows.filter((r) => r[1] < L[1]).length / rows.length) + '% of the last ' + rows.length + ' days. In the 3D view the near face is today and the far end is ' + rows.length + ' days ago; high clear water is positive gamma, red chop is negative.');
    put('dix', H.pts(L[2] * 100, 1) + '%');
    put('dixK', L[2] >= 0.45 ? 'Dark-pool index · buying' : 'Dark-pool index');
    const pct = rows.filter((r) => r[1] <= L[1]).length / rows.length;
    put('pct', pct >= 0.5 ? 'Top ' + Math.max(1, Math.round((1 - pct) * 100)) + '%' : 'Bottom ' + Math.max(1, Math.round(pct * 100)) + '%'); put('pctK', 'Of ' + rows.length + ' days');
    put('neg', rows.filter((r) => r[1] < 0).length + ' of ' + rows.length);
  },
  build(ctx, { g, rows }) {
    /* team-1225: a cut block of water, 250 days long. Its near face is today, its far end a year ago; the surface stands as high as that
       day's gamma. Glass calm where dealers damp moves, a dark red chop where they feed them. The line etched round the block is zero
       gamma. The cut side shows the whole year as one profile. One effect: the water. */
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(34, 1, 0.1, 400);
    const n = rows.length, gs = rows.map((r) => r[1]), gmax = Math.max(1e-6, ...gs.map(Math.abs));
    const norm = (x) => Math.sign(x) * Math.pow(Math.abs(x) / gmax, 0.8), HS = 3.0, L = rows[n - 1], posNow = L[1] >= 0;
    const zOf = (i) => -D / 2 + (n === 1 ? 1 : i / (n - 1)) * D;
    const sm = gs.map((_, i) => { let a = 0, w = 0; for (let k = -12; k <= 12; k++) { const j = i + k; if (j < 0 || j >= n) continue; const c = Math.exp(-k * k / 34); a += norm(gs[j]) * c; w += c; } return H.lerp(a / w, norm(gs[i]), H.smooth(n - 8, n - 1, i)); });
    const gAt = (z) => { const f = H.clamp((z + D / 2) / D, 0, 1) * (n - 1), i = Math.floor(f); return H.lerp(sm[i], sm[Math.min(n - 1, i + 1)], f - i); };
    /* the storm: how negative the days around here were (a single negative day already stirs the water) */
    const neg = gs.map((_, i) => { let a = 0, w = 0; for (let k = -4; k <= 4; k++) { const j = i + k; if (j < 0 || j >= n) continue; const c = Math.exp(-k * k / 6); a += Math.min(1, Math.max(0, -gs[j]) / (gmax * 0.12)) * c; w += c; } return H.clamp(a / w * 1.6, 0, 1); });
    const nAt = (z) => { const f = H.clamp((z + D / 2) / D, 0, 1) * (n - 1), i = Math.floor(f); return H.lerp(neg[i], neg[Math.min(n - 1, i + 1)], f - i); };
    const lo = Math.min(...sm), yB = Math.min(-0.9, lo * HS - 0.7);
    backdrop(scene, 0x010202, 0x020605);
    scene.environment = studio(ctx.renderer, { keyK: 2.6, rim: 0xc8ffe8, rimK: 4, fill: 0x7fd8b8, fillK: 0.7, room: 0x04100c });
    const sun = new THREE.DirectionalLight(0xffffff, 1.0); sun.position.set(-6, 7, -7); scene.add(sun);

    /* one shader for the top and the four cut sides: height + waves from the day (aG), light from the studio */
    const U = { uT: { value: 0 }, uRev: { value: 0 }, uHS: { value: HS }, uB: { value: yB }, uSel: { value: -9 } };
    const water = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.24, metalness: 0.0 });
    water.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, U);
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
        attribute float aG; attribute float aS; attribute float aN; attribute float aTop; uniform float uT; uniform float uRev; uniform float uHS; uniform float uB;
        varying float vG; varying float vH; varying float vTop; varying vec3 vP; varying float vC; varying float vS;
        float wav(vec2 p, float st, out vec2 gr){
          vec2 d1 = vec2(0.94, 0.34), d2 = vec2(-0.41, 0.91), d3 = vec2(0.66, -0.75), d4 = vec2(0.2, 0.98); float f2 = 1.3 + 2.0 * st, f3 = 2.4 + 3.4 * st, f4 = 3.7 + 4.0 * st;
          float a1 = 0.08, a2 = mix(0.05, 0.17, st), a3 = mix(0.012, 0.10, st), a4 = mix(0.006, 0.055, st);
          float q1 = dot(d1, p) * 0.7 + uT * 0.5, q2 = dot(d2, p) * f2 + uT * (0.7 + 0.9 * st), q3 = dot(d3, p) * f3 - uT * (0.9 + 1.2 * st), q4 = dot(d4, p) * f4 + uT * (1.1 + 1.5 * st);
          gr = d1 * 0.7 * a1 * cos(q1) + d2 * f2 * a2 * cos(q2) + d3 * f3 * a3 * cos(q3) + d4 * f4 * a4 * cos(q4);
          return a1 * sin(q1) + a2 * sin(q2) + a3 * sin(q3) + a4 * sin(q4);
        }`)
        .replace('#include <beginnormal_vertex>', `float rv = smoothstep(0.0, 1.0, clamp((uRev - (position.z / ${D.toFixed(1)} + 0.5)) * 5.0, 0.0, 1.0));
          float stm = aN; vec2 gr; float ww = wav(position.xz, stm, gr); float hh = aG * uHS * rv + ww;
          vec3 objectNormal = aTop > 1.5 ? normalize(vec3(-gr.x, 1.0, -(gr.y + aS * uHS * rv))) : vec3(normal);`)
        .replace('#include <begin_vertex>', 'vec3 transformed = vec3(position.x, aTop > 0.5 ? hh : uB, position.z); vG = aG; vH = transformed.y; vTop = aTop; vP = transformed; vC = ww; vS = stm;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        uniform float uB; uniform float uSel; varying float vG; varying float vH; varying float vTop; varying vec3 vP; varying float vC; varying float vS; uniform float uT;
        #define RIP 3
        ` + RIPPLE)
        .replace('#include <color_fragment>', `
          float st = vS; bool top = vTop > 1.5;
          vec3 deep = mix(vec3(0.0010, 0.012, 0.011), vec3(0.030, 0.003, 0.002), st), lit = mix(vec3(0.008, 0.125, 0.095), vec3(0.85, 0.060, 0.016), st);
          float dp = top ? clamp(0.30 + vH * 0.10 + vC * mix(1.4, 2.2, st), 0.0, 1.0) : pow(clamp((vH - uB) / max(0.4, -uB + 2.4), 0.0, 1.0), 1.7);
          diffuseColor.rgb = mix(deep, lit, dp);`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
          { float far = 1.0 - smoothstep(28.0, 85.0, length(vViewPosition)); vec2 q = vTop > 1.5 ? vP.xz : vec2(vP.x + vP.z, vP.y) * 0.8; vec2 gr2 = rp(q * 1.15, uT) * mix(0.05, 0.11, vS) * (0.35 + 0.65 * far) * (vTop > 1.5 ? 1.0 : 0.35);
            normal = normalize(normal + (viewMatrix * vec4(vTop > 1.5 ? vec3(-gr2.x, 0.0, -gr2.y) : vec3(gr2.x, gr2.y, gr2.x), 0.0)).xyz); }`)
        .replace('#include <lights_fragment_maps>', THREE.ShaderChunk.lights_fragment_maps.replace(/iblIrradiance \+= getIBLIrradiance\([^;]*;/, 'iblIrradiance += vec3(0.30, 0.42, 0.36);'))      // the water is near black: its soft light can be one constant
        .replace('#include <emissivemap_fragment>', `
          float px = max(fwidth(vH), 0.004), zl = top ? 0.0 : 1.0 - smoothstep(px, px * 2.2, abs(vH));
          totalEmissiveRadiance += diffuseColor.rgb * (top ? 0.35 : 1.0) + vec3(0.75, 0.95, 0.85) * zl * 0.55;
          float sd = max(fwidth(vP.z), 0.01), sl = 1.0 - smoothstep(0.03 + sd * 0.5, 0.03 + sd * 1.5, abs(vP.z - uSel)); totalEmissiveRadiance += vec3(1.0) * sl * 1.6;`);
    };
    const block = (() => {
      const nx = ctx.lite ? 36 : 40, nz = ctx.lite ? 180 : 200, P = [], N = [], G = [], S = [], NG = [], TP = [], I = [];
      const v = (x, z, nn, tp) => { P.push(x, 0, z); N.push(...nn); const q = gAt(z); G.push(q); NG.push(nAt(z)); S.push((gAt(z + 0.06) - gAt(z - 0.06)) / 0.12); TP.push(tp); return P.length / 3 - 1; };
      const top0 = 0; for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) v(-W / 2 + W * i / nx, -D / 2 + D * j / nz, [0, 1, 0], 2);
      for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = top0 + j * (nx + 1) + i, b = a + nx + 1; I.push(a, b, a + 1, b, b + 1, a + 1); }
      const wall = (m, at, nn, flip) => { let p = null; for (let k = 0; k <= m; k++) { const [x, z] = at(k / m), a = v(x, z, nn, 1), b = v(x, z, nn, 0); if (p) { if (flip) I.push(p[0], a, p[1], a, b, p[1]); else I.push(p[0], p[1], a, a, p[1], b); } p = [a, b]; } };
      wall(nx, (k) => [-W / 2 + W * k, D / 2], [0, 0, 1], false); wall(nx, (k) => [-W / 2 + W * k, -D / 2], [0, 0, -1], true);
      wall(nz, (k) => [W / 2, -D / 2 + D * k], [1, 0, 0], true); wall(nz, (k) => [-W / 2, -D / 2 + D * k], [-1, 0, 0], false);
      const b = new THREE.BufferGeometry(); b.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); b.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
      b.setAttribute('aG', new THREE.Float32BufferAttribute(G, 1)); b.setAttribute('aS', new THREE.Float32BufferAttribute(S, 1)); b.setAttribute('aTop', new THREE.Float32BufferAttribute(TP, 1)); b.setAttribute('aN', new THREE.Float32BufferAttribute(NG, 1)); b.setIndex(I); b.userData.topN = nx * nz * 6; return b;
    })();
    water.side = THREE.FrontSide;
    const world = new THREE.Group(); scene.add(world); const body = new THREE.Mesh(block, water); body.frustumCulled = false; body.userData.noMirror = true; world.add(body);
    const mir = mirror(scene, world, { y: yB - 0.02, keep: 0.86, fade: 15, color: 0x020504, glow: 0x010805 }); 
    /* the reflection: only the cut sides can show in the floor, at a seventh of the light, so it draws just them, unlit, without the fine waves (half the old frame cost) */
    const side = new THREE.BufferGeometry(); for (const k in block.attributes) side.setAttribute(k, block.attributes[k]); side.setIndex(new THREE.BufferAttribute(block.index.array.slice(block.userData.topN), 1));
    const twin = new THREE.Mesh(side, new THREE.ShaderMaterial({ uniforms: U,
      vertexShader: `attribute float aG; attribute float aN; attribute float aTop; uniform float uRev; uniform float uHS; uniform float uB; uniform float uT; varying float vH; varying float vS;
        void main(){ float rv = smoothstep(0.0, 1.0, clamp((uRev - (position.z / ${D.toFixed(1)} + 0.5)) * 5.0, 0.0, 1.0)); vS = aN;
          vH = aTop > 0.5 ? aG * uHS * rv + 0.08 * sin((position.x * 0.94 + position.z * 0.34) * 0.7 + uT * 0.5) : uB; gl_Position = projectionMatrix * modelViewMatrix * vec4(position.x, vH, position.z, 1.0); }`,
      fragmentShader: `uniform float uB; varying float vH; varying float vS;
        void main(){ float dp = pow(clamp((vH - uB) / max(0.4, -uB + 2.4), 0.0, 1.0), 1.7); vec3 c = mix(mix(vec3(0.0010, 0.012, 0.011), vec3(0.030, 0.003, 0.002), vS), mix(vec3(0.008, 0.125, 0.095), vec3(0.85, 0.060, 0.016), vS), dp);
          float px = max(fwidth(vH), 0.004); gl_FragColor = vec4(c * 1.5 + vec3(0.41, 0.52, 0.47) * (1.0 - smoothstep(px, px * 2.2, abs(vH))), 1.0); }` }));
    twin.renderOrder = 0.4; twin.frustumCulled = false; mir.twin.add(twin);

    let imin = 0; gs.forEach((x, i) => { if (x < gs[imin]) imin = i; });
    const bn = (x) => (x >= 0 ? '+' : '−') + H.pts(Math.abs(x), 1) + ' bn', yT = norm(L[1]) * HS;
    const tags = [
      { el: ctx.tag('<b>Today</b> <i>' + bn(L[1]) + '</i>', posNow ? '#C6FF5A' : '#FF9A5C', ''), p: new THREE.Vector3(-W / 2 + 0.4, yT + 0.35, D / 2), hide: true },
      { el: ctx.tag('<i>Zero line</i>', '#CFEFE0', 'r'), p: new THREE.Vector3(W / 2, 0, D / 2), hide: true },
    ];
    if (gs[imin] < 0 && imin < n - 8) tags.push({ el: ctx.tag('<b>' + H.md(rows[imin][0]) + '</b> <i>' + bn(gs[imin]) + '</i>', '#FF9A5C', ''), p: new THREE.Vector3(0, 0.5, zOf(imin)), hide: true });

    /* tap any day for its card; the slider walks the days and a line of light marks the one picked */
    const picks = [], pctOf = (x) => Math.round((100 * gs.filter((q) => q < x).length) / n);
    for (let i = 0; i < n; i++) {
      const c = { kick: i === n - 1 ? 'Today' : (n - 1 - i) + ' trading days ago', title: H.md(rows[i][0]) + ' ' + rows[i][0].slice(0, 4), color: gs[i] >= 0 ? '#C6FF5A' : '#FF7A3D', i,
        rows: [['Gamma', bn(gs[i])], ['Higher than', pctOf(gs[i]) + '% of days'], ['Dark-pool index', H.pts(rows[i][2] * 100, 1) + '%']],
        note: gs[i] >= 0 ? 'Positive: dealers sell rallies and buy dips, which damps moves.' : 'Negative: dealers chase the move, which makes swings bigger.' };
      for (const x of [-W / 3, 0, W / 3, W / 2]) picks.push({ ...c, p: new THREE.Vector3(x, sm[i] * HS, zOf(i)) });
    }
    const setLane = (i) => { U.uSel.value = i < 0 ? -99 : zOf(i); };
    setLane(-1);
    const sc = (ctx.scrub || (() => null))({ walk: true, label: 'Walk ' + n + ' days', n, value: n - 1, fmt: (i) => H.md(rows[i][0]) + ' · ' + (gs[i] >= 0 ? '+' : '−') + H.pts(Math.abs(gs[i]), 1),
      on: (i, held) => { setLane(held ? i : -1); if (!held && sc) sc.value(n - 1); if (ctx.redraw) ctx.redraw(); } });

    return {
      scene, camera, target: new THREE.Vector3(0, 0.1, 0.6), tags, picks, passes: [new Grade({ exposure: 1.05 })],
      frame: innerWidth < 900 ? { w: 8.1, h: 6.4 } : { w: 7.6, h: 6.4 },
      onPick: (it) => { setLane(it ? it.i : -1); if (it && sc) sc.value(it.i); },
      update(t) { U.uT.value = t; U.uRev.value = H.lerp(-0.05, 1.25, H.ease(t / 2.6)); for (const q of tags) q.hide = t < 2.4; },
    };
  },
};
boot(hub);
