/* Hub 06 · Gamma field (day-1219-hubs). Dealer gamma (GEX, SqueezeMetrics free file) over the last 250 days (nq/hubs/gamma.json, built
 * nightly by tools/hubs/gamma_build.py from data/GEX_1d.csv) as a living surface: oldest day at the back, today at the front. Its height is
 * that day's gamma; where gamma is positive the field is calm glass (dealers damp moves), where it turns negative it is a storm of chop
 * with bright crests (dealers chase moves). A glass sheet is the zero line. Today is a pulse that ripples out from the front edge. Above the
 * right edge floats the dark-pool index (DIX) as a ribbon of beads. Market data only, never an account. Focal point: today's pulse.
 * day-1220-hubs-liquidity (owner 12-20 "make each one look better with more information"): the flip line (zero gamma) is a cliff edge at
 * the front with how far today sits above / below it and how often a reading like today's flipped within a week; the run of days in
 * today's regime glows (the streak); the sheet says in plain words what dealers do today, the next-day NQ range after similar readings
 * (gamma.json next_range, NQ futures bars) and the dark-pool index 5-day vs 20-day average (gamma.json dix). */
import { boot, json, put, H, THREE } from './hubs.js?v=7';

const W = 14, D = 22;               // field width (x) and depth (z: days)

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
  bloom: { strength: 0.9, radius: 0.55, threshold: 0.4 },
  orbit: { yaw: 0.32, pitch: 0.4, dist: 27, minPitch: 0.08, maxPitch: 1.25, drift: 0.12 },
  scout: { match: /^NQ WEEK/, prefer: /2% down day/i },
  one({ g, rows }) {                                        // day-1219-hubplus: today in one line
    const L = rows[rows.length - 1], pct = Math.round((100 * rows.filter((r) => r[1] < L[1]).length) / rows.length);
    const st = g.streak && g.streak.days, sg = L[1] >= 0 ? 'positive' : 'negative';
    const say = (g.regime && g.regime.say) || (L[1] >= 0 ? 'Dealers calm moves down' : 'Dealers make moves bigger');
    return say + (L[1] >= 0 ? ' (they sell rallies and buy dips). ' : ' (they chase the move). ') + 'Gamma ' + (L[1] >= 0 ? '+' : '') + H.pts(L[1], 1) + ' bn, higher than ' + pct + '% of ' + rows.length + ' days'
      + (st ? ', ' + (st === 1 ? 'the first day ' + sg : st + ' days in a row ' + sg) : '') + '.';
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
    put('cap', pos ? 'Positive gamma: big players damp moves. Calm glass is positive gamma, a storm is negative; the front edge is today.'
      : 'Negative gamma: moves get bigger. Calm glass is positive gamma, a storm is negative; the front edge is today.');
    put('dix', H.pts(L[2] * 100, 1) + '%');
    put('dixK', L[2] >= 0.45 ? 'Dark-pool index · buying' : 'Dark-pool index');
    const pct = rows.filter((r) => r[1] <= L[1]).length / rows.length;
    put('pct', pct >= 0.5 ? 'Top ' + Math.max(1, Math.round((1 - pct) * 100)) + '%' : 'Bottom ' + Math.max(1, Math.round(pct * 100)) + '%'); put('pctK', 'Of ' + rows.length + ' days');
    put('neg', rows.filter((r) => r[1] < 0).length + ' of ' + rows.length);
  },
  build(ctx, { g, rows }) {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 400);
    const n = rows.length, gs = rows.map((r) => r[1]);
    const gmax = Math.max(1e-6, ...gs.map(Math.abs));
    const norm = (g) => Math.sign(g) * Math.pow(Math.abs(g) / gmax, 0.7);          // gentle compression: small readings still show
    const zOf = (i) => -D / 2 + (n === 1 ? 1 : i / (n - 1)) * D;
    const HS = 2.1;                                                                    // height of the biggest reading

    /* sky: dark green-black, a faint horizon */
    scene.add(new THREE.Mesh(new THREE.SphereGeometry(180, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'varying vec3 vD; void main(){ float y = vD.y; vec3 c = mix(vec3(0.02,0.04,0.03), vec3(0.002,0.004,0.004), smoothstep(-0.05,0.5,y)); gl_FragColor = vec4(c,1.0); }',
    })));

    /* the field: per-vertex gamma (aG, its z-slope aS), the waves and the shading in the shaders */
    const sx = ctx.lite ? 56 : 96, sz = ctx.lite ? 120 : 200;
    const geo = new THREE.PlaneGeometry(W, D, sx, sz); geo.rotateX(-Math.PI / 2);
    const pos = geo.attributes.position, nv = pos.count, aG = new Float32Array(nv), aS = new Float32Array(nv), aDay = new Float32Array(nv);
    const sm = gs.map((g, i) => 0.25 * gs[Math.max(0, i - 1)] + 0.5 * g + 0.25 * gs[Math.min(n - 1, i + 1)]);      // a 3-day blend: rolling glass, not steps
    const gAt = (z) => { const f = H.clamp((z + D / 2) / D, 0, 1) * (n - 1), i = Math.floor(f), k = f - i, e = k * k * (3 - 2 * k); return H.lerp(norm(sm[i]), norm(sm[Math.min(n - 1, i + 1)]), e); };
    for (let v = 0; v < nv; v++) { const z = pos.getZ(v); aG[v] = gAt(z); aS[v] = (gAt(z + 0.05) - gAt(z - 0.05)) / 0.1; aDay[v] = (z + D / 2) / D; }
    geo.setAttribute('aG', new THREE.BufferAttribute(aG, 1)); geo.setAttribute('aS', new THREE.BufferAttribute(aS, 1)); geo.setAttribute('aDay', new THREE.BufferAttribute(aDay, 1));
    const stDays = (g.streak && g.streak.days) || 0, posNow = gs[n - 1] >= 0;
    const U = { uT: { value: 0 }, uA: { value: 0 }, uHS: { value: HS }, uFront: { value: D / 2 }, uP: { value: 0 }, uRev: { value: 0 },
      uSt: { value: Math.max(0.012, Math.min(1, stDays / Math.max(1, n - 1))) }, uSO: { value: 0 }, uSC: { value: new THREE.Color(posNow ? 0xc6ff5a : 0xff7a3d) } };
    const field = new THREE.Mesh(geo, new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: true, side: THREE.DoubleSide,
      vertexShader: `uniform float uT; uniform float uHS; uniform float uFront; uniform float uP; uniform float uRev;
        attribute float aG; attribute float aS; attribute float aDay; varying float vG; varying vec3 vN; varying vec3 vW; varying float vCrest; varying float vDay; varying float vPulse;
        float wav(vec2 p, float storm, out vec2 grad){
          float calmA = 0.05, stA = 0.05 + 0.32 * storm;
          vec2 d1 = normalize(vec2(1.0, 0.35)), d2 = normalize(vec2(-0.45, 1.0)), d3 = normalize(vec2(0.8, -0.9));
          float f1 = 0.55, f2 = 1.4 + 1.6 * storm, f3 = 2.6 + 2.2 * storm;
          float s1 = sin(dot(d1, p) * f1 + uT * 0.6), s2 = sin(dot(d2, p) * f2 + uT * (1.0 + 1.4 * storm)), s3 = sin(dot(d3, p) * f3 - uT * (1.3 + 2.0 * storm));
          float c1 = cos(dot(d1, p) * f1 + uT * 0.6), c2 = cos(dot(d2, p) * f2 + uT * (1.0 + 1.4 * storm)), c3 = cos(dot(d3, p) * f3 - uT * (1.3 + 2.0 * storm));
          float a1 = calmA * 1.6, a2 = mix(calmA * 0.5, stA, storm), a3 = stA * 0.55 * storm;
          grad = d1 * f1 * a1 * c1 + d2 * f2 * a2 * c2 + d3 * f3 * a3 * c3;
          return a1 * s1 + a2 * s2 + a3 * s3;
        }
        void main(){
          vec3 p = position; float storm = smoothstep(0.0, -0.35, aG) ; storm = max(storm, 0.0);
          vec2 gr; float w = wav(p.xz, storm, gr);
          float rev = smoothstep(aDay - 0.08, aDay, uRev);
          float base = aG * uHS * rev;
          /* today's pulse: rings from the front centre */
          vec2 c = vec2(0.0, uFront); float r = length(p.xz - c);
          float ph = r * 2.2 - uT * 2.6; float env = exp(-r * 0.22) * uP;
          float pulse = sin(ph) * 0.12 * env; vec2 pg = (p.xz - c) / max(r, 1e-3) * cos(ph) * 2.2 * 0.12 * env;
          p.y = base + w * (0.4 + 0.6 * rev) + pulse;
          vec2 g2 = gr + pg + vec2(0.0, aS * uHS * rev);
          vN = normalize(vec3(-g2.x, 1.0, -g2.y));
          vG = aG; vCrest = w; vDay = aDay; vPulse = env * (0.5 + 0.5 * sin(ph));
          vec4 wp = modelMatrix * vec4(p, 1.0); vW = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }`,
      fragmentShader: `uniform float uA; uniform float uT; uniform float uSt; uniform float uSO; uniform vec3 uSC; varying float vG; varying vec3 vN; varying vec3 vW; varying float vCrest; varying float vDay; varying float vPulse;
        void main(){
          vec3 n = normalize(vN); vec3 V = normalize(cameraPosition - vW);
          if (dot(n, V) < 0.0) n = -n;
          float fr = pow(1.0 - max(dot(n, V), 0.0), 3.0);
          vec3 L = normalize(vec3(-0.4, 0.8, 0.5)); vec3 Hh = normalize(L + V);
          float storm = smoothstep(0.0, -0.35, vG);
          float spec = pow(max(dot(n, Hh), 0.0), mix(260.0, 40.0, storm));
          float dif = max(dot(n, L), 0.0);
          vec3 calm = mix(vec3(0.02, 0.10, 0.09), vec3(0.10, 0.32, 0.26), dif) + vec3(0.55, 1.0, 0.85) * fr * 0.45 + vec3(0.9, 1.0, 0.95) * spec * 0.6;
          float crest = smoothstep(0.12, 0.34, vCrest) * storm;
          vec3 wild = mix(vec3(0.10, 0.02, 0.02), vec3(0.42, 0.10, 0.05), dif) + vec3(1.0, 0.45, 0.2) * fr * 0.5 + vec3(0.50, 0.80, 1.00) * (spec * 0.6 + crest * 0.9);
          vec3 col = mix(calm, wild, storm);
          float lines = smoothstep(0.92, 1.0, abs(sin(vDay * 3.14159 * 12.0))) * 0.08;
          col += vec3(0.6, 1.0, 0.35) * lines * (1.0 - storm);
          col += vec3(0.78, 1.0, 0.36) * vPulse * 0.9;
          /* the streak: the run of days in today's regime glows, a slow wave running toward today */
          float sb = smoothstep(1.0 - uSt - 0.012, 1.0 - uSt + 0.004, vDay);
          col += uSC * sb * uSO * (0.32 + 0.22 * sin(uT * 3.0 - vDay * 60.0));
          float fade = smoothstep(0.0, 0.12, vDay);
          gl_FragColor = vec4(col * uA * (0.25 + 0.75 * fade), 1.0);
        }`,
    }));
    scene.add(field);

    /* the zero line: a glass sheet with a faint grid; negative days dip under it */
    const zero = new THREE.Mesh(new THREE.PlaneGeometry(W + 1.2, D + 1.2), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec2 vU; void main(){ vU = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `uniform float uA; varying vec2 vU; void main(){ vec2 g = abs(fract(vU / 1.0) - 0.5); float l = smoothstep(0.47, 0.5, max(g.x, g.y));
        float e = smoothstep(0.0, 0.3, min(min(vU.x + 7.6, 7.6 - vU.x), min(vU.y + 11.6, 11.6 - vU.y)));
        gl_FragColor = vec4(vec3(0.5, 0.9, 0.55) * (0.018 + l * 0.07) * e * uA, 1.0); }`,
    }));
    zero.rotation.x = -Math.PI / 2; zero.position.y = 0.0; scene.add(zero);

    /* DIX: a ribbon of beads above the right edge; its own height scale (35% -> 55%) */
    const dixY = (d) => HS + 1.0 + (H.clamp(d, 0.33, 0.56) - 0.33) / 0.23 * 2.2, xR = W / 2 + 0.7;
    const step = Math.max(1, Math.floor(n / 125)), dp = [], dl = [];
    for (let i = 0; i < n; i += step) dp.push(xR, dixY(rows[i][2]), zOf(i));
    if ((n - 1) % step) dp.push(xR, dixY(rows[n - 1][2]), zOf(n - 1));
    for (let k = 0; k + 3 < dp.length; k += 3) dl.push(dp[k], dp[k + 1], dp[k + 2], dp[k + 3], dp[k + 4], dp[k + 5]);
    const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.Float32BufferAttribute(dp, 3));
    const dm = new THREE.PointsMaterial({ size: 0.24, map: ctx.glowTexture(64), color: 0xe9fff0, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    scene.add(new THREE.Points(dg, dm));
    const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(dl, 3));
    const lm = new THREE.LineBasicMaterial({ color: 0x9fe8b0, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    scene.add(new THREE.LineSegments(lg, lm));

    /* today: a pulsing light at the front edge, standing on today's gamma */
    const L = rows[n - 1], yT = norm(L[1]) * HS, zT = D / 2;
    const tc = L[1] >= 0 ? 0xc6ff5a : 0xff7a3d;
    const beacon = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: tc, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    beacon.position.set(0, yT + 0.25, zT); scene.add(beacon);
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, Math.abs(yT) + 3.2, 6, 1, true), new THREE.MeshBasicMaterial({ color: tc, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    stem.position.set(0, yT + 0.25 + (Math.abs(yT) + 3.2) / 2 - 0.1, zT); scene.add(stem);

    /* day-1220: the flip line = zero gamma, a cliff edge across the front: a bright rim on the zero sheet, a curtain of light falling from
       it (the drop into negative gamma) and a dashed measure from today's reading down (or up) to it */
    const zF = D / 2 + 0.45, warnC = 0xff7a3d;
    const rimM = new THREE.MeshBasicMaterial({ color: warnC, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    const rim = new THREE.Mesh(new THREE.BoxGeometry(W + 1.2, 0.035, 0.035), rimM); rim.position.set(0, 0, zF); scene.add(rim);
    const curM = new THREE.ShaderMaterial({
      uniforms: { uT: U.uT, uO: { value: 0 }, uC: { value: new THREE.Color(warnC) } }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'uniform float uT; uniform float uO; uniform vec3 uC; varying vec2 vU; void main(){ float d = 1.0 - vU.y; float fall = 0.55 + 0.45 * sin(d * 18.0 + uT * 3.0 + sin(vU.x * 40.0) * 0.6); float e = smoothstep(0.0, 0.06, vU.x) * smoothstep(1.0, 0.94, vU.x); gl_FragColor = vec4(uC * exp(-d * 3.2) * fall * e * 0.45 * uO, 1.0); }',
    });
    const cur = new THREE.Mesh(new THREE.PlaneGeometry(W + 1.2, 1.8), curM); cur.position.set(0, -0.9, zF); scene.add(cur);
    const yT0 = norm(L[1]) * HS, mx = W / 2 - 1.1;
    const msG = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(mx, yT0, zF), new THREE.Vector3(mx, 0, zF)]);
    const msM = new THREE.LineDashedMaterial({ color: 0xffffff, dashSize: 0.12, gapSize: 0.09, transparent: true, opacity: 0, depthWrite: false });
    const ms = new THREE.Line(msG, msM); ms.computeLineDistances(); scene.add(ms);
    const flipW = g.flip && g.flip.week != null ? ' · flips in a week ' + Math.round(g.flip.week * 100) + '%' : '';
    let imin = 0, imax = 0; gs.forEach((g, i) => { if (g < gs[imin]) imin = i; if (g > gs[imax]) imax = i; });
    const tags = [
      { el: ctx.tag('<b>Today</b> <i>' + (L[1] >= 0 ? '+' : '') + H.pts(L[1], 1) + ' bn · ' + (L[1] >= 0 ? 'dealers calm moves' : 'dealers make moves bigger') + '</i>', '#' + new THREE.Color(tc).getHexString(), 'r'), p: new THREE.Vector3(0, yT + 3.3, zT), hide: true },
      { el: ctx.tag('<b>Flip line</b> <i>' + H.pts(Math.abs(L[1]), 1) + ' bn ' + (L[1] >= 0 ? 'above' : 'below') + flipW + '</i>', '#ff9a5c', ''), p: new THREE.Vector3(mx, Math.min(0, yT0) - 0.25, zF), hide: true },
      { el: ctx.tag('<b>' + stDays + (stDays === 1 ? ' day' : ' days') + '</b> <i>in a row ' + (posNow ? 'positive' : 'negative') + '</i>', '#' + new THREE.Color(tc).getHexString(), 'r'), p: new THREE.Vector3(-W / 2, norm(L[1]) * HS + 0.1, D / 2 - U.uSt.value * D), hide: true },
      { el: ctx.tag('<b>DIX</b> <i>' + H.pts(L[2] * 100, 1) + '% · dark-pool index</i>', '#e9fff0', 'r'), p: new THREE.Vector3(xR, dixY(L[2]) + 0.25, zT), hide: true },
      { el: ctx.tag('<i>Lowest ' + H.pts(gs[imin], 1) + ' bn · ' + H.md(rows[imin][0]) + '</i>', '#ff7a3d', ''), p: new THREE.Vector3(-W / 2, norm(gs[imin]) * HS, zOf(imin)), hide: true },
      { el: ctx.tag('<i>' + n + ' days ago</i>', '#9fe8b0', ''), p: new THREE.Vector3(-W / 2, 0.2, -D / 2), hide: true },
    ];
    if (imax !== n - 1) tags.push({ el: ctx.tag('<i>Highest +' + H.pts(gs[imax], 1) + ' bn · ' + H.md(rows[imax][0]) + '</i>', '#c6ff5a', ''), p: new THREE.Vector3(-W / 2, norm(gs[imax]) * HS + 0.2, zOf(imax)), hide: true });

    /* day-1219-hubplus: tap any day on the field (or a DIX bead) for its card; the slider walks the days and a lane of light marks the one picked */
    const picks = [], pctOf = (g) => Math.round((100 * gs.filter((x) => x < g).length) / n);
    const dayCard = (i) => ({ kick: i === n - 1 ? 'Today' : (n - 1 - i) + ' trading days ago', title: H.md(rows[i][0]) + ' ' + rows[i][0].slice(0, 4), color: gs[i] >= 0 ? '#C6FF5A' : '#FF7A3D', i,
      rows: [['Gamma', (gs[i] >= 0 ? '+' : '') + H.pts(gs[i], 1) + ' bn'], ['Higher than', pctOf(gs[i]) + '% of days'], ['Dark-pool index', H.pts(rows[i][2] * 100, 1) + '%']],
      note: gs[i] >= 0 ? 'Positive: dealers sell rallies and buy dips, which damps moves.' : 'Negative: dealers chase the move, which makes swings bigger.' });
    for (let i = 0; i < n; i++) { const c = dayCard(i), y = norm(sm[i]) * HS; picks.push({ ...c, p: new THREE.Vector3(-W / 4, y, zOf(i)) }, { ...c, p: new THREE.Vector3(W / 4, y, zOf(i)) }, { ...c, p: new THREE.Vector3(xR, dixY(rows[i][2]), zOf(i)) }); }
    const laneM = new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    const laneG = new THREE.BufferGeometry(); laneG.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(6 * 2), 3));
    const lane = new THREE.LineSegments(laneG, laneM); scene.add(lane);
    let sel = -1;
    const setLane = (i) => {
      sel = i; if (i < 0) return; const y = norm(sm[i]) * HS + 0.06, z = zOf(i), a = laneG.attributes.position;
      a.setXYZ(0, -W / 2, y, z); a.setXYZ(1, W / 2, y, z); a.setXYZ(2, W / 2 + 0.7, 0, z); a.setXYZ(3, W / 2 + 0.7, dixY(rows[i][2]), z); a.needsUpdate = true;
      laneM.color.set(gs[i] >= 0 ? 0xd8ff9a : 0xffa070);
    };
    const sc = (ctx.scrub || (() => null))({ label: 'Walk ' + n + ' days', n, value: n - 1, fmt: (i) => H.md(rows[i][0]) + ' · ' + (gs[i] >= 0 ? '+' : '') + H.pts(gs[i], 1),
      on: (i, held) => { setLane(held ? i : -1); if (ctx.redraw) ctx.redraw(); } });

    return {
      scene, camera, target: new THREE.Vector3(0, -0.2, 1.8), tags, picks,
      onPick: (it) => { setLane(it ? it.i : -1); if (it && sc) sc.value(it.i); },
      fit: (a) => (a < 0.7 ? 1.3 : a < 1.1 ? 1.0 : 0.95),
      shift: (a) => (a < 0.8 ? 0.15 : 0),
      update(t) {
        U.uT.value = t; U.uA.value = H.ease(t / 1.4);
        U.uRev.value = H.lerp(-0.1, 1.1, H.ease(t / 3.2));                 // the days rise from oldest to today
        U.uP.value = H.smooth(2.6, 3.6, t);
        const q = H.smooth(2.4, 3.4, t);
        dm.opacity = q; lm.opacity = 0.7 * q;
        const b = 0.5 + 0.5 * Math.sin(t * 2.6);
        beacon.material.opacity = q * (0.7 + 0.3 * b); beacon.scale.setScalar(1.1 + 0.35 * b);
        stem.material.opacity = 0.5 * q;
        const c = H.smooth(3.0, 4.2, t), cb = 0.75 + 0.25 * Math.sin(t * 2.2);
        rimM.opacity = c * cb; curM.uniforms.uO.value = c; msM.opacity = 0.7 * c; U.uSO.value = H.smooth(3.2, 4.4, t);
        laneM.opacity = sel >= 0 ? 0.75 + 0.25 * Math.sin(t * 4) : 0;
        for (const g of tags) g.hide = t < 3.4;
      },
    };
  },
};
boot(hub);
