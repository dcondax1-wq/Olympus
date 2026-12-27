/* Data hub graveyard (wave 12-26, lane d-bots): every tested and rejected idea as a glass lamp in a night field he can walk through.
 * One lamp = one idea (nq/hubs/graveyard.json, tools/hubs/graveyard_build.py). Colour and stretch of the path = why it died, size = how many versions were
 * tried. The light on the sand and on the grass comes from the lamps, nothing else shines. The search lights only what matches. */
import { boot, json, put } from './hubs.js?v=10';
import { GLSL, px, filmed } from './filmkit.js?v=4';
import { H, THREE, $, el, day, trails, zero, firstOpen, reduced } from './bots_kit.js?v=1';

const PHONE = innerWidth < 900, Z0 = 12, Z1 = -128, WALK = 44;
const COL = ['#5B96FF', '#FF5C7C', '#35D6C2', '#A58BFF', '#8AA4CC', '#F07BE0', '#E4FFF6'];
const SHORT = ['no better than ours', 'lost after costs', 'worked, then stopped', 'only luck', 'too few trades', 'could not be used', 'still watched'];
const pathX = (z) => 6.5 * Math.sin(z * 0.052 + 0.6) + 2.4 * Math.sin(z * 0.121);
const land = (x, z) => 1.1 * Math.sin(x * 0.06 + 1.3) * Math.cos(z * 0.045) + 0.5 * Math.sin(x * 0.15 + z * 0.09) + 2.2 * H.smooth(17, 46, Math.abs(x - pathX(z)));

const FOG = 'vec3 mist(vec3 c, float d){ float f = 1. - exp(-pow(d / 92., 1.7)); return mix(c, vec3(.0022,.0052,.0100), f); }';
const LV = 'uniform sampler2D uL; float lamp(float i){ return texture2D(uL, vec2((i + .5) / 512., .5)).r; }';
const BV = LV + `attribute vec3 aC; attribute vec2 aS; uniform float uPx; uniform float uTime; varying vec3 vC; varying float vA; varying float vD; varying float vS;
  void main(){ float on = lamp(aS.y); vec4 mv = modelViewMatrix * vec4(position + vec3(sin(uTime * .5 + aS.y) * .05, 0., 0.), 1.); vD = length(mv.xyz); vC = aC; vA = on; vS = aS.y; gl_Position = projectionMatrix * mv; gl_PointSize = min(uPx * aS.x * 6.4 / max(-mv.z, .2), 900.); if (-mv.z < .9) gl_Position = vec4(2.,2.,2.,1.); }`;
const BF = GLSL + `varying vec3 vC; varying float vA; varying float vD; varying float vS;
  void main(){ vec2 q = (gl_PointCoord * 2. - 1.) * vec2(1., -1.) * 3.2; float r = length(q); if (r > 3.2) discard; float fade = exp(-pow(vD / 140., 1.8)), a = vA;
    float aa = fwidth(r) * 1.2, in1 = smoothstep(1. + aa, 1. - aa, r); vec3 c = vec3(0.);
    float z = sqrt(max(0., 1. - r * r)); vec2 fq = q * vec2(1., .9) - vec2(sin(vS * 3.) * .06, -.05); float fil = exp(-dot(fq, fq) * 9.), coil = exp(-abs(length(fq * vec2(1.5, 1.)) - .26) * 26.);
    c += in1 * (vC * vC * (.16 + .8 * pow(1. - z, 2.)) + vC * fil * 1.5 + mix(vC, vec3(1.), .72) * (coil * .9 + exp(-dot(fq, fq) * 46.) * 1.6)) * a;
    c += in1 * (vec3(.75,.88,1.) * smoothstep(.80, .97, dot(normalize(vec3(q, z + .001)), normalize(vec3(-.52,.62,.60)))) * (.05 + .30 * a));     /* the window of the sky in the glass */
    c += in1 * vec3(.02,.03,.045) * pow(1. - z, 3.);
    float o = max(r - 1., 0.); c += vC * (exp(-o * 3.6) * .26 + exp(-o * 1.5) * .06) * (1. - in1) * a * smoothstep(3.2, 1.8, r);
    c = (1. - exp(-c * mix(2.5, 1.05, smoothstep(26., 7., vD)))) * fade;                       /* close to the eye the glass is glass, far away it is a light */
    gl_FragColor = vec4(c, in1 * .82 * smoothstep(1.2, 3., vD)); }`;
const SV = LV + `attribute vec3 iA; attribute vec3 iB; attribute vec3 iC; attribute vec4 iD; attribute float iS; uniform vec2 uVP; varying vec3 vC; varying float vU; varying float vA; varying float vX;
  void main(){ vec4 a = projectionMatrix * modelViewMatrix * vec4(iA, 1.), b = projectionMatrix * modelViewMatrix * vec4(iB, 1.); if (a.w < .9 || b.w < .9) { gl_Position = vec4(2.,2.,2.,1.); return; }
    vec2 d = normalize((b.xy / b.w - a.xy / a.w) * uVP); vec4 p = mix(a, b, position.x); float hw = max(iS * uVP.y / p.w, .55) + .5; p.xy += vec2(-d.y, d.x) * position.y * hw / uVP * 2. * p.w; vX = position.y; vU = position.x; vC = iC; vA = lamp(iD.x) * exp(-pow(p.w / 95., 1.8)) * min(1., iS * uVP.y / p.w * 2.4 + .25); gl_Position = p; }`;
const SF = 'varying vec3 vC; varying float vU; varying float vA; varying float vX; void main(){ float e = 1. - vX * vX; gl_FragColor = vec4(vC * (.12 + .9 * vU * vU * vU + .28 * exp(-vU * 9.)) * e * vA * .8 + vec3(.010,.014,.02) * e * vA, 1.); }';

const hub = {
  id: 'graveyard', still: 6, clear: 0x000103, oneK: 'So far',
  bloom: { strength: 0.36, radius: 0.6, threshold: 0.5 },
  orbit: { yaw: 0.16, pitch: PHONE ? 0.24 : 0.17, dist: 46, minPitch: 0.05, maxPitch: 1.1, minDist: 18, maxDist: 120, drift: 0.05 },
  async data() { const d = await json('../../nq/hubs/graveyard.json'); if (!d.ideas || !d.ideas.length) throw new Error('no ideas in graveyard.json'); return d; },
  one: (d) => d.one,
  text(d) {
    put('big', H.int(d.n)); put('asof', day(d.asof)); put('where', 'Tested to ' + H.md(d.asof));
    const c = d.causes.map((x) => x[2]), book = d.ideas.filter((r) => r[4] > 1).length;
    put('mean', 'Easy edges are gone. In the biggest round, ' + d.round[0] + ' known strategies from books and papers, in ' + H.int(d.round[1]) + ' versions, took the same exam: ' + (d.round[2] || 'none') + ' passed. '
      + c[1] + ' ideas lost once costs were in and ' + c[2] + ' worked in one stretch only, so a good half year proves little. And ' + c[0] + ' changes to our own rules did not improve them: leaving them alone has been the better choice.');
    put('src', d.src + '. ' + d.n + ' ideas written down from ' + day(d.since) + ' to ' + day(d.asof) + '. Simulated tests.');
    const n = d.fams.map((f, i) => [f, d.ideas.filter((r) => r[1] === i).length, d.ideas.filter((r) => r[1] === i && r[2] === 6).length]).sort((a, b) => b[1] - a[1]).slice(0, 10);
    zero($('gyFams'), n.map((f) => ({ k: f[0], n: f[2] ? f[2] + ' still watched' : 'none left', v: f[1], s: String(f[1]) })));
  },
  build(ctx, d) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(46, 1, 0.4, 500), I = d.ideas, N = I.length, rnd = H.rng(1226), C = COL.map((c) => new THREE.Color(c));
    /* the path: worst news first, hope at the end. Inside a stretch the newest stand in front */
    const order = I.map((_, i) => i).sort((a, b) => I[a][2] - I[b][2] || String(I[b][3]).localeCompare(I[a][3]) || a - b), P = new Array(N), big = new Float32Array(N), done = [];
    order.forEach((id, k) => {
      const zc = Z0 + (Z1 - Z0) * (k + 0.5) / N; let best = null, bd = -1;
      for (let q = 0; q < 26; q++) { const z = zc + (rnd() - 0.5) * 7, s = rnd() < 0.5 ? -1 : 1, x = pathX(z) + s * (2.7 + 15 * Math.pow(rnd(), 0.85)); let m = 99; for (let j = Math.max(0, done.length - 60); j < done.length; j++) m = Math.min(m, Math.hypot(done[j][0] - x, done[j][1] - z)); if (m > bd) { bd = m; best = [x, z]; } }
      done.push(best); big[id] = H.clamp(0.26 + 0.085 * Math.log(I[id][4]), 0.26, 1.0); const g = land(best[0], best[1]); P[id] = new THREE.Vector3(best[0], g + 0.95 + rnd() * 1.5 + big[id], best[1]); P[id].g = g; });
    const zone = d.causes.map((_, c) => { const z = I.map((r, i) => (r[2] === c ? P[i].z : null)).filter((v) => v != null); return { a: Math.max(...z), b: Math.min(...z), m: z.reduce((s, v) => s + v, 0) / z.length }; });

    /* one byte a lamp: how brightly it burns. The search, a cause and the entrance only write here */
    const lit = new Float32Array(512).fill(1), goal = new Float32Array(512).fill(1), L = new THREE.DataTexture(new Uint8Array(512 * 4).fill(255), 512, 1, THREE.RGBAFormat); L.needsUpdate = true;
    const U = { uL: { value: L }, uVP: px.VP, uTime: { value: 0 }, uPx: { value: 1000 } };
    const mat = (v, f, o = {}) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: U, vertexShader: v, fragmentShader: f, ...o });

    /* the ground: dark sand with wind lines; lit only by the lamps standing on it (soft pools, one a lamp) */
    const gg = new THREE.PlaneGeometry(200, 220, 130, 150); gg.rotateX(-Math.PI / 2); gg.translate(0, 0, -52); const gp = gg.attributes.position; for (let i = 0; i < gp.count; i++) gp.setY(i, land(gp.getX(i), gp.getZ(i))); gg.computeVertexNormals();
    const SAND = 'float sand(vec2 p){ float w = fbm2(p * .22) * 5.; return .55 + .28 * sin(p.y * 5.2 + p.x * 1.1 + w * 2.2) * .5 + .5 * (n2(p * 9.) - .5); }';
    const ground = new THREE.Mesh(gg, new THREE.ShaderMaterial({ vertexShader: 'varying vec3 vW; varying vec3 vN; void main(){ vW = position; vN = normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: GLSL + FOG + SAND + 'varying vec3 vW; varying vec3 vN; void main(){ float s = sand(vW.xz), d = length(cameraPosition - vW); vec3 c = vec3(.0028,.0042,.0068) * (.5 + s) * (.6 + .8 * max(dot(normalize(vN), normalize(vec3(-.5,.6,-.6))), 0.)); gl_FragColor = vec4(film(mist(c, d)), 1.); }' })); ground.renderOrder = 0; scene.add(ground);
    const pool = new THREE.InstancedBufferGeometry(), pc = new Float32Array(N * 3), pcol = new Float32Array(N * 3), pr = new Float32Array(N * 2); pool.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1]), 3)); pool.setIndex([0, 2, 1, 0, 3, 2]);
    for (let i = 0; i < N; i++) { pc.set([P[i].x, P[i].g + 0.06, P[i].z], 3 * i); const c = C[I[i][2]]; pcol.set([c.r, c.g, c.b], 3 * i); pr.set([big[i], i], 2 * i); }
    pool.setAttribute('aP', new THREE.InstancedBufferAttribute(pc, 3)); pool.setAttribute('aC', new THREE.InstancedBufferAttribute(pcol, 3)); pool.setAttribute('aS', new THREE.InstancedBufferAttribute(pr, 2)); pool.instanceCount = N;
    const pools = new THREE.Mesh(pool, mat(LV + 'attribute vec3 aP; attribute vec3 aC; attribute vec2 aS; varying vec3 vC; varying vec2 vQ; varying vec3 vW; void main(){ vQ = position.xz; vC = aC * lamp(aS.y) * (.55 + aS.x * 1.3); vW = aP + position * (2.6 + 4.6 * aS.x); gl_Position = projectionMatrix * modelViewMatrix * vec4(vW, 1.); }',
      GLSL + SAND + 'varying vec3 vC; varying vec2 vQ; varying vec3 vW; void main(){ float r = length(vQ), f = pow(max(0., 1. - r), 2.2), d = length(cameraPosition - vW); gl_FragColor = vec4(vC * f * (.13 + .44 * sand(vW.xz)) * exp(-pow(d / 110., 1.8)), 1.); }', { depthTest: false })); pools.frustumCulled = false; pools.renderOrder = 1; scene.add(pools);

    /* grass: every blade takes its light from the lamp next to it */
    const GN = ctx.lite ? 4000 : 11000, ga = new Float32Array(GN * 4), gc = new Float32Array(GN * 4); let gn = 0;
    for (let k = 0; k < GN; k++) { const i = Math.floor(rnd() * N), a = rnd() * 6.283, r = 0.15 + 2.6 * Math.pow(rnd(), 0.7), x = P[i].x + r * Math.cos(a), z = P[i].z + r * Math.sin(a); if (Math.abs(x - pathX(z)) < 1.25) continue;
      ga.set([x, land(x, z), z, 0.28 + rnd() * 0.75], 4 * gn); const c = C[I[i][2]], f = 1 / (1 + r * r * 1.1); gc.set([c.r * f, c.g * f, c.b * f, i], 4 * gn); gn++; }
    const bl = new THREE.InstancedBufferGeometry(); bl.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, 0, 1, 0]), 3)); bl.setAttribute('aP', new THREE.InstancedBufferAttribute(ga.subarray(0, gn * 4), 4)); bl.setAttribute('aC', new THREE.InstancedBufferAttribute(gc.subarray(0, gn * 4), 4)); bl.instanceCount = gn;
    const grass = new THREE.Mesh(bl, mat(LV + `attribute vec4 aP; attribute vec4 aC; uniform float uTime; varying vec3 vC; varying float vU; void main(){ float t = position.y, s = fract(aP.x * 7.31 + aP.z * 3.17); vec3 p = aP.xyz; p.y += t * aP.w; p.x += (s - .5) * .5 * t * t + sin(uTime * .8 + aP.x * .35 + aP.z * .2) * .07 * t * t; vec4 mv = viewMatrix * vec4(p, 1.); mv.x += position.x * (.016 + .0005 * -mv.z); vU = t; vC = aC.rgb * lamp(aC.w) * exp(-pow(length(mv.xyz) / 70., 1.8)); gl_Position = projectionMatrix * mv; }`,
      'varying vec3 vC; varying float vU; void main(){ gl_FragColor = vec4(vC * (.05 + .42 * vU), 1.); }', { side: THREE.DoubleSide })); grass.frustumCulled = false; grass.renderOrder = 2; scene.add(grass);

    /* stems and lamps */
    const A = new Float32Array(N * 3), B = new Float32Array(N * 3), D = new Float32Array(N * 4), S = new Float32Array(N), lp = new Float32Array(N * 3), sz = new Float32Array(N * 2);
    for (let i = 0; i < N; i++) { A.set([P[i].x + Math.sin(i * 7) * 0.12, P[i].g, P[i].z], 3 * i); B.set([P[i].x, P[i].y - big[i] * 0.96, P[i].z], 3 * i); D.set([i, 0, 0, 0], 4 * i); S[i] = 0.022 + big[i] * 0.02; }
    const lc = new Float32Array(N * 3); I.map((_, i) => i).sort((a, b) => P[a].z - P[b].z).forEach((i, k) => { lp.set([P[i].x, P[i].y, P[i].z], 3 * k); sz.set([big[i], i], 2 * k); lc.set(pcol.subarray(3 * i, 3 * i + 3), 3 * k); });      /* far lamps first: glass in front covers glass behind */
    const st = trails(A, B, pcol, D, S, U, 0), stems = new THREE.Mesh(st.g, mat(SV, SF)); stems.frustumCulled = false; stems.renderOrder = 3; scene.add(stems);
    const bg = new THREE.BufferGeometry(); bg.setAttribute('position', new THREE.BufferAttribute(lp, 3)); bg.setAttribute('aC', new THREE.BufferAttribute(lc, 3)); bg.setAttribute('aS', new THREE.BufferAttribute(sz, 2));
    const lamps = new THREE.Points(bg, mat(BV, BF, { blending: THREE.NormalBlending, premultipliedAlpha: true })); lamps.frustumCulled = false; lamps.renderOrder = 4; scene.add(lamps);
    const sky = new THREE.Mesh(new THREE.SphereGeometry(400, 32, 20), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, vertexShader: 'varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: GLSL + 'varying vec3 vD; void main(){ float y = max(normalize(vD).y + .04, 0.); vec3 c = vec3(.0004,.0007,.0014) + vec3(.0022,.0060,.0110) * exp(-y * 9.) + vec3(.004,.010,.014) * exp(-y * 34.); gl_FragColor = vec4(film(c), 1.); }' })); sky.renderOrder = -1; scene.add(sky);

    /* names: a cause at the edge of its stretch; three lamps the walker passes; the search's best three */
    const tags = zone.map((z, c) => { const zz = c === 6 ? z.m : H.lerp(z.a, z.b, 0.3), x = pathX(zz) + (c % 2 ? 4 : -4); return { key: c < 2 || c === 6 ? 1 : 0, cause: c, el: ctx.tag('<b>' + d.causes[c][2] + '</b> <i>' + SHORT[c] + '</i>', COL[c]), p: new THREE.Vector3(x, land(x, zz) + 4.6, zz) }; });
    const near = [0, 1, 2].map(() => { const g = { key: 1, near: true, id: -1, el: ctx.tag('<i></i>', '#fff'), p: new THREE.Vector3(), hide: true }; tags.push(g); return g; });
    const name = (g, id) => { if (g.id === id) return; g.id = id; g.w = null; const e = g.el.querySelector('i'); e.textContent = I[id][0]; g.el.style.setProperty('--tag-c', COL[I[id][2]]); g.p.copy(P[id]); g.p.y += big[id] + 0.25; };

    const word = (r) => [r[0], d.fams[r[1]], r[5], r[7]].join(' ').toLowerCase(), named = (r) => [r[0], d.fams[r[1]], r[5]].join(' ').toLowerCase();
    const picks = I.map((r, i) => ({ i, p: P[i], color: COL[r[2]], kick: 'Written down ' + day(r[3]), title: r[0], rows: [['Why it died', r[2] === 6 ? 'Not dead yet' : d.causes[r[2]][0]], ['Kind', d.fams[r[1]]], ['Versions tried', r[4] > 1 ? H.int(r[4]) : 'One'],
      ...(r[6] ? [['Won per 1 lost', r[6][0] + ' to 2025, then ' + r[6].slice(1).join(', ') + ' in 2026']] : [])], note: r[5] || d.causes[r[2]][1] }));
    const S1 = { q: '', cause: -1, hits: null }; window.HUB.field = S1;
    const apply = () => { const t = S1.q.trim().toLowerCase().split(/\s+/).filter(Boolean); S1.hits = t.length || S1.cause >= 0 ? I.map((r, i) => i).filter((i) => (S1.cause < 0 || I[i][2] === S1.cause) && t.every((w) => word(I[i]).includes(w))) : null;
      if (S1.hits) { const own = (i) => t.every((w) => named(I[i]).includes(w)); S1.own = S1.hits.filter(own).length; S1.hits.sort((a, b) => own(b) - own(a) || (I[b][2] === 6) - (I[a][2] === 6)); }      // by name first, then the ones that only used it
      for (let i = 0; i < N; i++) goal[i] = S1.hits ? 0.045 : 1; if (S1.hits) for (const i of S1.hits) goal[i] = 1; put('big', H.int(S1.hits ? S1.hits.length : N)); put('bigK', S1.hits ? 'of ' + N + ' ideas lit' : 'ideas tested'); if (ctx.still) lit.set(goal); if (ctx.redraw) ctx.redraw(); };
    const inp = $('gyFind'), said = $('gySaid'), hits = $('gyHits'), cs = $('gyCauses'), CB = [];
    const list = () => { hits.textContent = ''; const q = S1.q.trim(); if (!q) { said.textContent = ''; return; } const h = S1.hits || [];
      said.textContent = h.length ? (S1.own ? S1.own + (S1.own === 1 ? ' test' : ' tests') + ' on "' + q + '"' + (h.length > S1.own ? ', ' + (h.length - S1.own) + ' more that used it' : '') : h.length + (h.length === 1 ? ' test' : ' tests') + ' that used "' + q + '"') + '. ' + ({ 0: 'None', 1: 'One' }[h.filter((i) => I[i][2] === 6).length] || h.filter((i) => I[i][2] === 6).length) + ' still on watch.' : 'Not on the list. Nobody here has tested "' + q + '" by that name.';
      for (const i of h.slice(0, 8)) { const li = el('li'), b = el('button'), dot = el('i'); b.type = 'button'; b.style.setProperty('--c', COL[I[i][2]]); b.append(el('b', '', I[i][0]), dot, document.createTextNode(d.causes[I[i][2]][0] + '. ' + (I[i][5] || day(I[i][3])))); b.addEventListener('click', () => { const x = b.lastChild; x.textContent = d.causes[I[i][2]][0] + '. ' + (I[i][5] || d.causes[I[i][2]][1]) + ' ' + (I[i][4] > 1 ? H.int(I[i][4]) + ' versions, ' : '') + day(I[i][3]) + '.'; }); li.append(b); hits.append(li); }
      if (h.length > 8) hits.append(el('li', 'more', 'And ' + (h.length - 8) + ' more, lit in the field.')); };
    if (inp) { inp.addEventListener('input', () => { S1.q = inp.value; if (S1.cause >= 0) { S1.cause = -1; CB.forEach((b) => b.setAttribute('aria-pressed', 'false')); } apply(); list(); }); inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') inp.blur(); }); }
    if (cs) d.causes.forEach((c, k) => { const b = el('button'), dot = el('i'); b.type = 'button'; b.style.setProperty('--c', COL[k]); b.setAttribute('aria-pressed', 'false'); b.append(dot, el('span', '', c[0]), el('b', '', String(c[2]))); CB.push(b); cs.append(b);
      b.addEventListener('click', () => { S1.cause = S1.cause === k ? -1 : k; if (inp) inp.value = ''; S1.q = ''; list(); CB.forEach((x, j) => x.setAttribute('aria-pressed', String(j === S1.cause))); $('gyWhy').textContent = S1.cause < 0 ? 'Tap one to light only those lamps.' : c[1]; apply(); }); });
    const ask = $('gyAsk'); if (ask) { ask.hidden = false; ask.addEventListener('click', () => { const m = document.querySelector('.hub-more'), c = document.querySelector('.hub-card'); if (m && !c.classList.contains('is-open') && innerWidth < 900) m.click(); if (inp) { inp.focus({ preventScroll: true }); c.scrollTop = Math.max(0, inp.getBoundingClientRect().top - c.getBoundingClientRect().top + c.scrollTop - 72); } }); }

    /* the walk */
    const NW = 100, zAt = (u) => Z0 + 7 + (Z1 + 6 - Z0 - 7) * u / (NW - 1), F = { run: false, u: 0, goal: 0, k: 0, on: false }; S1.walk = F;
    const where = (z) => { const n = new Array(7).fill(0); P.map((p, i) => [Math.abs(p.z - z), I[i][2]]).sort((a, b) => a[0] - b[0]).slice(0, 7).forEach((x) => { n[x[1]]++; }); const b = n.indexOf(Math.max(...n)); return SHORT[b][0].toUpperCase() + SHORT[b].slice(1); };
    const sc = ctx.scrub({ label: 'Walk the field', walk: false, n: NW, value: NW - 1, fmt: (i) => (F.on || i < NW - 1 ? where(zAt(i) - 15) : 'The whole field'),
      on: (i, held) => { if (held) { F.run = false; F.goal = i; F.on = i < NW - 1; if (ctx.still) { F.u = i; } } else { F.on = F.run = true; F.u = F.goal = i >= NW - 1 ? 0 : i; } if (ctx.redraw) ctx.redraw(); } });
    const cv = $('hubGl'); cv.addEventListener('pointerdown', () => { if (F.run) { const b = document.querySelector('.hub-scrub-b'); if (b) b.click(); } });
    const eye = new THREE.Vector3(), look = new THREE.Vector3(), m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion(), tg = new THREE.Vector3(1.5, PHONE ? 1 : 0.5, PHONE ? -20 : -14), intro = !ctx.still && firstOpen('graveyard'), v3 = new THREE.Vector3(); let t0 = null;

    return filmed({ scene, camera, target: tg, tags, picks: () => (S1.hits ? picks.filter((p) => goal[p.i] > 0.5) : picks),
      resize(w, h, dpr) { U.uPx.value = h * dpr / (2 * Math.tan(camera.fov * Math.PI / 360)); },
      update(t, dt, cam) {
        if (t0 == null) t0 = t; const tt = t - t0, e = (k) => (dt && !reduced() ? 1 - Math.exp(-dt * k) : 1); U.uTime.value = t;
        const by = L.image.data; for (let i = 0; i < N; i++) { lit[i] += (goal[i] - lit[i]) * e(6); const a = intro ? H.smooth(0, 0.7, tt - 0.3 - 2.6 * (Z0 - P[i].z) / (Z0 - Z1)) : 1; by[4 * i] = Math.round(255 * lit[i] * a); } L.needsUpdate = true;      /* the entrance: the lamps come on down the path */
        if (F.run) { F.u = Math.min(NW - 1, F.u + dt * (NW - 1) / WALK); F.goal = F.u; if (sc) sc.value(Math.round(F.u)); if (F.u >= NW - 1) { F.run = false; F.on = false; } } else if (F.on) F.u += (F.goal - F.u) * e(5);
        F.k = H.clamp(F.k + (F.on ? 1 : -1) * (dt ? dt / 1.6 : 1), 0, 1);
        if (cam.position.y < land(cam.position.x, cam.position.z) + 1.2) { cam.position.y = land(cam.position.x, cam.position.z) + 1.2; cam.lookAt(tg); }
        if (F.k > 0) { const z = zAt(F.u), z2 = z - 9; eye.set(pathX(z), land(pathX(z), z) + 2.5, z); look.set(pathX(z2) * 0.9 + eye.x * 0.1, land(pathX(z2), z2) + 1.9, z2); m4.lookAt(eye, look, cam.up); q4.setFromRotationMatrix(m4); const k = F.k * F.k * (3 - 2 * F.k); cam.position.lerp(eye, k); cam.quaternion.slerp(q4, k); cam.updateMatrixWorld(); }
        for (const g of tags) if (!g.near) g.hide = F.k > 0.3 || !!S1.hits || (intro && tt < 3);
        /* the walker reads the lamps just ahead, one at a time on each side; a search names its first three */
        if (S1.hits) { const h = S1.hits.slice(0, 60).filter((i) => { v3.copy(P[i]).project(cam); return v3.z < 1 && v3.x > (PHONE ? -0.9 : -0.25) && v3.x < 0.6 && v3.y > -0.7 && v3.y < 0.8; }); near.forEach((g, j) => { g.hide = F.k > 0.3 || h[j] == null; if (h[j] != null) name(g, h[j]); }); }
        else if (F.k > 0.7) { const z = zAt(F.u), c = [null, null]; for (let i = 0; i < N; i++) { const a = z - P[i].z; if (a < 5.5 || a > (PHONE ? 30 : 18)) continue; v3.copy(P[i]).project(cam); if (Math.abs(v3.x) > 0.82) continue; const s = v3.x < 0 ? 0 : 1, w = a - big[i] * 6 - (near[s].id === i && !near[s].hide ? 5 : 0); if (!c[s] || w < c[s][1]) c[s] = [i, w]; } near.forEach((g, s) => { g.hide = !c[s]; if (c[s]) name(g, c[s][0]); }); }
        else near.forEach((g) => { g.hide = true; });
      } }, { redraw: ctx.redraw, dist: 46, hw: PHONE ? 10.5 : 19, hh: PHONE ? 11 : 11 });
  },
};
boot(hub);
