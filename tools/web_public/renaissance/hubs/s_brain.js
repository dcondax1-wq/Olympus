/* Hub 04 · Research galaxy (day-1218-hubs). The research memory graph (renaissance/kgraph.json, the vault notes and their links) as a
 * spiral galaxy, on purpose unlike the Brain view sphere (brainview.html): every star is a note, placed by its DATE along one of three arms
 * (research write-ups and decisions; backtest trades; days, weeks and months), oldest near the core, newest at the rim; notes without a
 * date (hubs, strategies, rules, lessons, research families, news, apps) are the bright core. Lines are the real links. The stars arrive in
 * date order when the hub opens (the memory building up). Look: deep space, ice cyan, coral, white core. The account notes are left out.
 * day-1220-hubs-events: research stars wear their verdict (kept green, testing blue, rejected rose, notes grey; key in the sheet), a
 * constellation line runs through the findings behind the live strategy (oldest to newest), tap a star = the finding in plain words,
 * search lights the matching stars, and a comet circles the rim carrying what was learned this week. The words come from
 * nq/hubs/research.json (tools/hubs/research_build.py, nightly: public-safe, no $, no names); without it the page works as before.
 * team wave 12-25 (t-hubs-a): photographed, not drawn: five sheets of gas and dust give the disc thickness (the arms are the notes' own three
 * spirals, dust lanes on their inner edge), the core is a warm bulge that no longer burns out, stars are small and sharp. Sparks removed. */
import { boot, json, maybe, put, H, THREE } from './hubs.js?v=12';
import { bake, filmed, sheet } from './filmkit.js?v=6';

const ARM = { research: 0, decide: 0, trade: 1, day: 2, week: 2, month: 2 };
const COL = { research: 0x5fe1ff, decide: 0xc6ff5a, trade: 0xff8a6b, day: 0x9db8ff, week: 0xd9e4ff, month: 0xffffff,
  hub: 0xe0f3ff, strategy: 0x6bc4ff, lesson: 0x7cf0c8, rule: 0x7cf0c8, family: 0x5fe1ff, news: 0xffb86b, app: 0xc8d0dc };
const ARMNAME = ['Research + decisions', 'Backtest trades', 'Days and weeks'];
const RMAX = 62, RMIN = 7;
const VCOL = { kept: 0x57e389, testing: 0x6cb8ff, rejected: 0xff5470, note: 0x8fa3b8 };
const VWORD = { kept: 'Kept: a rule or finding we use', testing: 'Testing: promising, still being checked', rejected: 'Rejected: failed the proof', note: 'Note: a finding or background' };
const VKICK = { kept: 'Kept finding', testing: 'Being tested', rejected: 'Rejected idea', note: 'Research note' };

/** FNV-1a 32-bit, hex: the public id research_build.py gives a write-up (its file name is never published in research.json) */
function fnv(s) { let h = 0x811c9dc5; s = String(s); for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return ('0000000' + h.toString(16)).slice(-8); }

function when(row) {
  const s = row[7] || '', id = String(row[0] || '');
  let m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s) || /(\d{4})-(\d{2})-(\d{2})/.exec(id);
  if (m) return Date.UTC(+m[1], +m[2] - 1, +m[3]);
  m = /(\d{4})-W(\d{2})/.exec(id); if (m) return Date.UTC(+m[1], 0, 1) + (+m[2] - 1) * 7 * 864e5;
  m = /(\d{4})-(\d{2})$/.exec(id); if (m) return Date.UTC(+m[1], +m[2] - 1, 15);
  return null;
}

const hub = {
  id: 'brain', still: 7, clear: 0x000104,
  bloom: { strength: 0.4, radius: 0.6, threshold: 0.7 },
  orbit: { yaw: 0.2, pitch: 0.82, dist: 150, minPitch: 0.12, maxPitch: 1.45, drift: 0.08 },
  scout: { prefer: /revenue|margin/i },
  full({ keep }) {                                           // day-1219-hubplus: today in one line
    const ts = keep.map((n) => n.t).filter((t) => t != null && t <= Date.now()); if (!ts.length) return '';
    const t1 = Math.max(...ts), wk = keep.filter((n) => n.t != null && n.t > t1 - 7 * 864e5 && n.t <= t1), by = {};
    wk.forEach((n) => { const a = ARM[n.k]; if (a !== undefined) by[a] = (by[a] || 0) + 1; });
    const top = Object.entries(by).sort((a, b) => b[1] - a[1])[0];
    return H.int(wk.length) + ' notes added in the week to ' + H.md(new Date(t1).toISOString()) + (top ? ', most on the ' + ARMNAME[+top[0]].toLowerCase() + ' arm' : '') + '; the rim is the newest memory, the core the rules it keeps.';
  },
  one(data) {                                               // 12-25: one plain sentence; the longer line stays in 'More'
    sheet(hub.full(data));
    const c = data.rj && data.rj.counts; if (!c) return H.int(data.keep.length) + ' linked notes hold what Olympus has learned about NQ.';
    /* counts are write-ups, not ideas, and 'kept' ones are not all wins: never say that many ideas passed */
    const n = ['kept', 'testing', 'rejected', 'note'].reduce((a, k) => a + (c[k] || 0), 0);
    return H.int(n) + ' research write-ups on NQ: ' + H.int(c.rejected || 0) + ' reject an idea and ' + H.int(c.testing || 0) + ' are still being tested.';
  },
  async data() {
    const g = await json('../kgraph.json');
    if (!g || !g.n || !g.n.length) throw new Error('renaissance/kgraph.json has no notes');
    const keys = g.g.map((x) => x[0]), skip = keys.indexOf('account');
    const keep = [], map = new Int32Array(g.n.length).fill(-1);
    g.n.forEach((row, i) => { if (row[2] !== skip) { map[i] = keep.length; keep.push({ k: keys[row[2]] || 'app', deg: row[3] || 0, t: when(row), name: row[0], sum: row[6] }); } });
    const e = []; for (let k = 0; k + 1 < g.e.length; k += 2) { const a = map[g.e[k]], b = map[g.e[k + 1]]; if (a >= 0 && b >= 0) e.push(a, b); }
    const rj = await maybe('../../nq/hubs/research.json'), byId = new Map(), at = new Map();
    if (rj && Array.isArray(rj.findings)) for (const f of rj.findings) if (f && f.id) byId.set(f.id, f);
    keep.forEach((n, i) => { if (n.k !== 'research') return; const h = fnv(n.name); at.set(h, i); if (byId.has(h)) n.f = byId.get(h); });
    const live = rj && Array.isArray(rj.live) ? rj.live.map((id) => at.get(id)).filter((i) => i !== undefined) : [];
    const week = rj && Array.isArray(rj.week) ? rj.week.filter((w) => w && w.t).map((w) => ({ ...w, i: w.id && at.has(w.id) ? at.get(w.id) : -1 })) : [];
    return { g, keep, e, rj, live, week };
  },
  text({ g, keep, e, rj }) {
    put('asof', 'updated ' + H.md(g.asof));
    const c = (rj && rj.counts) || null, key = document.getElementById('brKey');
    if (key) key.hidden = !c;
    if (c) for (const k of ['kept', 'testing', 'rejected', 'note']) put('v-' + k, H.int(c[k] || 0));
    if (!rj) { const st = document.querySelector('[data-k="stale"]'); if (st) { st.hidden = false; st.textContent = 'The plain-words findings file is missing: stars show their kind only until tonight\u2019s update.'; } }
    else { const ageD = Math.round((Date.parse(new Date().toLocaleDateString('en-CA', { timeZone: 'America/New_York' })) - Date.parse(String(rj.asof).slice(0, 10))) / 864e5); const st = document.querySelector('[data-k="stale"]'); if (st && ageD > 2) { st.hidden = false; st.textContent = 'Findings file from ' + H.md(String(rj.asof)) + ' (' + Math.round(ageD) + ' days old).'; } }
    put('big', H.int(keep.length)); put('links', H.int(e.length / 2));
    put('research', H.int(keep.filter((n) => n.k === 'research').length));
    const ts = keep.map((n) => n.t).filter((t) => t != null), a = new Date(Math.min(...ts)), b = new Date(Math.max(...ts));
    put('span', ts.length ? H.MON[a.getUTCMonth()] + ' ' + a.getUTCFullYear() + ' – ' + H.MON[b.getUTCMonth()] + ' ' + b.getUTCFullYear() : '—');
  },
  build(ctx, { keep, e, live, week }) {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, 1, 0.5, 3000);
    const pathSprites = [], _p = new THREE.Vector3();
    const N = keep.length, rnd = H.rng(20261218), pos = new Float32Array(N * 3), col = new Float32Array(N * 3), size = new Float32Array(N), fa = new Float32Array(N), hl = new Float32Array(N), hl0 = new Float32Array(N);
    const ts = keep.map((n) => n.t).filter((t) => t != null), t0 = Math.min(...ts), t1 = Math.max(...ts);
    const gauss = () => { let u = 0; for (let i = 0; i < 3; i++) u += rnd(); return (u - 1.5) / 1.5; };
    const c = new THREE.Color(), armEnd = [null, null, null], armN = [0, 0, 0];
    /* day-1220: each arm spans its own dates (the research arm is months, the days arm a year), so every arm uses the whole spiral */
    const aT0 = [t0, t0, t0], aT1 = [t1, t1, t1], seen = [false, false, false];
    for (const n of keep) { const arm = ARM[n.k]; if (n.t == null || arm === undefined) continue; if (!seen[arm]) { aT0[arm] = aT1[arm] = n.t; seen[arm] = true; } else { if (n.t < aT0[arm]) aT0[arm] = n.t; if (n.t > aT1[arm]) aT1[arm] = n.t; } }
    /* half by date, half by order: a month with 40 write-ups spreads out instead of piling into one bright knot */
    const rank = new Float32Array(N), armCount = [0, 0, 0];
    for (let arm = 0; arm < 3; arm++) {
      const ids = []; keep.forEach((n, i) => { if (n.t != null && ARM[n.k] === arm) ids.push(i); });
      ids.sort((x, y) => keep[x].t - keep[y].t); ids.forEach((i, k) => { rank[i] = k; }); armCount[arm] = ids.length;
    }
    keep.forEach((n, i) => {
      const arm = ARM[n.k];
      if (n.t != null && arm !== undefined) {
        const f = 0.5 * ((n.t - aT0[arm]) / Math.max(1, aT1[arm] - aT0[arm])) + 0.5 * (rank[i] / Math.max(1, armCount[arm] - 1)), r = RMIN + (RMAX - RMIN) * f, th = arm * (Math.PI * 2 / 3) + f * Math.PI * 1.6;
        const w = 1.0 + 3.0 * f, off = gauss() * w, ang = th + gauss() * 0.04;
        pos[3 * i] = Math.cos(ang) * (r + off); pos[3 * i + 2] = Math.sin(ang) * (r + off); pos[3 * i + 1] = gauss() * (0.6 + 1.6 * (1 - f));
        fa[i] = 0.08 + 0.9 * f; armN[arm]++;
        if (!armEnd[arm] || f > armEnd[arm].f) armEnd[arm] = { f, th, r };
      } else {
        const u = rnd() * 2 - 1, ph = rnd() * Math.PI * 2, rr = 7 * Math.pow(rnd(), 1.6), s = Math.sqrt(1 - u * u);
        pos[3 * i] = Math.cos(ph) * s * rr; pos[3 * i + 1] = u * rr * 0.55; pos[3 * i + 2] = Math.sin(ph) * s * rr; fa[i] = rnd() * 0.06;
      }
      c.set(n.f ? VCOL[n.f.v] || 0x8fa3b8 : COL[n.k] || 0xc8d0dc); col[3 * i] = c.r; col[3 * i + 1] = c.g; col[3 * i + 2] = c.b;
      size[i] = 1.6 + Math.log2(1 + n.deg) * 0.85 + (n.f && n.f.v !== 'note' ? 0.8 : 0);
    });
    const gal = new THREE.Group(); scene.add(gal);
    const liveSet = new Set(live); for (const i of live) hl0[i] = 0.35;
    for (const w of week) if (w.i >= 0) hl0[w.i] = 0.6;
    hl.set(hl0);

    /* the stars: soft cores, bigger for notes with more links; they arrive in date order */
    const sg = new THREE.BufferGeometry();
    sg.setAttribute('position', new THREE.BufferAttribute(pos, 3)); sg.setAttribute('color', new THREE.BufferAttribute(col, 3));
    sg.setAttribute('size', new THREE.BufferAttribute(size, 1)); sg.setAttribute('f', new THREE.BufferAttribute(fa, 1));
    const hlA = new THREE.BufferAttribute(hl, 1); sg.setAttribute('hl', hlA);
    const U = { uGrow: { value: 0 }, uPx: { value: 1 }, uT: { value: 0 }, uSearch: { value: 0 } };
    const stars = new THREE.Points(sg, new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true,
      vertexShader: `attribute float size; attribute float f; attribute float hl; uniform float uGrow; uniform float uPx; uniform float uT; uniform float uSearch; varying vec3 vC; varying float vA;
        void main(){ float h = hl * (0.75 + 0.25 * sin(uT * 3.0 + position.x)); vC = mix(color, vec3(1.0), 0.35 * h);
          vA = smoothstep(f - 0.04, f + 0.01, uGrow) * mix(1.0, 0.14 + 0.86 * step(0.9, hl), uSearch); vec4 mv = modelViewMatrix * vec4(position, 1.0);
          float tw = 0.85 + 0.15 * sin(uT * 1.7 + position.x * 0.9 + position.z * 0.7);
          gl_PointSize = size * uPx * tw * (1.0 + 1.1 * h) * (190.0 / -mv.z) * (0.4 + 0.6 * vA); gl_Position = projectionMatrix * mv; }`,
      fragmentShader: `varying vec3 vC; varying float vA; void main(){ vec2 d = gl_PointCoord - 0.5; float r = length(d) * 2.0; if (r > 1.0) discard;
          float a = 0.16 * exp(-r * r * 5.0) + 1.1 * exp(-r * r * 46.0); gl_FragColor = vec4(mix(vC, vec3(1.0), 0.55 * exp(-r * r * 70.0)) * a * vA, a * vA); }`,
    }));
    gal.add(stars);

    /* the links: faint, fading with length (local filaments bright, long spans almost gone) */
    const ne = e.length / 2, lp = new Float32Array(ne * 6), lc = new Float32Array(ne * 6);
    for (let k = 0; k < ne; k++) {
      const a = e[2 * k], b = e[2 * k + 1];
      const dx = pos[3 * a] - pos[3 * b], dy = pos[3 * a + 1] - pos[3 * b + 1], dz = pos[3 * a + 2] - pos[3 * b + 2], L = Math.sqrt(dx * dx + dy * dy + dz * dz);
      const al = L > 22 ? 0 : 0.05 * Math.exp(-L / 7);
      lp.set([pos[3 * a], pos[3 * a + 1], pos[3 * a + 2], pos[3 * b], pos[3 * b + 1], pos[3 * b + 2]], 6 * k);
      lc.set([col[3 * a] * al, col[3 * a + 1] * al, col[3 * a + 2] * al, col[3 * b] * al, col[3 * b + 1] * al, col[3 * b + 2] * al], 6 * k);
    }
    const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.BufferAttribute(lp, 3)); lg.setAttribute('color', new THREE.BufferAttribute(lc, 3));
    const lm = new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    gal.add(new THREE.LineSegments(lg, lm));

    /* the gas: five sheets a little apart in height, so the disc has a thickness when it turns. The arms are the notes' own spirals */
    const gasU = { uA: { value: 0 }, uT: U.uT }, gas = [], gasG = new THREE.CircleGeometry(RMAX * 1.28, 96);
    for (const [i, h] of (ctx.lite ? [-1.6, 0, 1.6] : [-3.4, -1.6, 0, 1.6, 3.4]).entries()) {
      const w = Math.exp(-h * h / 7) * (ctx.lite ? 0.5 : 0.34);
      /* painted once at the start (it never changes), then shown as a picture: five sheets of moving maths would warm the phone */
      const map = bake(ctx.renderer, ctx.lite ? 512 : 1024, `uniform float uW; uniform float uH;
          void main(){ vec2 vU = (vUv * 2. - 1.) * ${(RMAX * 1.28).toFixed(2)}; float r = length(vU); float f = clamp((r - ${RMIN.toFixed(1)}) / ${(RMAX - RMIN).toFixed(1)}, -.1, 1.3), th = atan(vU.y, vU.x);
            float wob = (fbm2(vU * .09 + uH) - .47) * 2.4, best = 0., lane = 0., arm = 0.;
            for (int k = 0; k < 3; k++) { float d = mod(th - (float(k) * 2.0943951 + f * 5.0265482) + 3.14159265, 6.2831853) - 3.14159265; d = d * r * .62 + wob * (2. + 5. * f); float w = 4.2 + 8.5 * f;
              float g = exp(-d * d / (w * w)); if (g > best) { best = g; arm = float(k); } lane = max(lane, exp(-pow((d + w * .62) / (w * .30), 2.))); }
            float cl = fbm2(vU * .17 + uH * .3), fi = fbm2(vU * .52 - uH), out1 = smoothstep(1.28, .75, r / ${RMAX.toFixed(1)}), n = .10 + 1.5 * pow(smoothstep(.26, .86, cl * .62 + fi * .45), 1.6);
            vec3 cool = arm < .5 ? vec3(.26,.52,.62) : arm < 1.5 ? vec3(.62,.40,.36) : vec3(.34,.42,.70);
            vec3 c = mix(vec3(1.,.80,.64) * 1.1, cool, smoothstep(4., 30., r)) * (best * n * 1.15 + .16 * exp(-r * .03) * (.4 + fi)) * out1;
            c += vec3(1.,.36,.44) * best * pow(smoothstep(.52, .86, fbm2(vU * .33 + 9.)), 2.) * smoothstep(12., 26., r) * out1 * .9;                    /* knots where stars are born */
            float bu = exp(-r * r / 52.) + .35 * exp(-r / 7.); c += vec3(1.,.83,.68) * bu * 1.0;
            float du = lane * smoothstep(.30, .62, fi * .6 + cl * .5) * smoothstep(5., 12., r) * out1;
            c *= 1. - .72 * du; float a = clamp(du * .55 + best * n * .18, 0., 1.) * uW;
            gl_FragColor = vec4((film(c * uW * .34) - film(vec3(0.))), a); }`, { uniforms: { uW: { value: w }, uH: { value: h } } });
      const m = new THREE.Mesh(gasG, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, premultipliedAlpha: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
        uniforms: { ...gasU, uMap: { value: map } }, vertexShader: 'varying vec2 vU; void main(){ vU = vec2(uv.x, 1. - uv.y); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
        fragmentShader: 'uniform sampler2D uMap; uniform float uA; varying vec2 vU; void main(){ gl_FragColor = texture2D(uMap, vU) * uA; }' }));
      m.rotation.x = -Math.PI / 2; m.position.y = h; m.renderOrder = i - 10; gal.add(m); gas.push(m);
    }

    /* far stars behind everything (decoration, never counted: the caption counts notes only) */
    const NB = 900, bp = new Float32Array(NB * 3), r2 = H.rng(9);
    for (let i = 0; i < NB; i++) { const u = r2() * 2 - 1, ph = r2() * Math.PI * 2, s = Math.sqrt(1 - u * u), R = 700 + r2() * 300; bp[3 * i] = Math.cos(ph) * s * R; bp[3 * i + 1] = u * R; bp[3 * i + 2] = Math.sin(ph) * s * R; }
    const bg = new THREE.BufferGeometry(); bg.setAttribute('position', new THREE.BufferAttribute(bp, 3));
    scene.add(new THREE.Points(bg, new THREE.PointsMaterial({ size: 1.4, sizeAttenuation: false, color: 0x6f7c8f, transparent: true, opacity: 0.55, depthWrite: false })));

    const tags = [], hex = (k) => '#' + new THREE.Color(k).getHexString();

    /* day-1220: the live strategy's path: a line of light through the findings behind it, oldest to newest, a pulse running along it */
    let path = null; const pathU = { uT: { value: 0 }, uA: { value: 0 } };
    if (live.length > 1) {
      const pts = live.map((i) => new THREE.Vector3(pos[3 * i], pos[3 * i + 1] + 0.6, pos[3 * i + 2]));
      path = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, false, 'centripetal'), live.length * 24, 0.16, 8, false), new THREE.ShaderMaterial({
        uniforms: pathU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
        fragmentShader: `uniform float uT; uniform float uA; varying vec2 vUv; void main(){ float run = exp(-pow((fract(vUv.x - uT * 0.06) - 0.5) * 9.0, 2.0));
          float a = (0.45 + 0.5 * run) * uA; gl_FragColor = vec4(mix(vec3(0.34, 0.89, 0.54), vec3(0.9, 1.0, 0.95), run) * a, a); }`,
      }));
      gal.add(path);
      for (const i of live) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0x8dffb4, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending })); sp.position.set(pos[3 * i], pos[3 * i + 1] + 0.6, pos[3 * i + 2]); sp.scale.setScalar(2.6); gal.add(sp); pathSprites.push(sp); }
      const li = live[live.length - 1], lp = new THREE.Vector3(pos[3 * li], pos[3 * li + 1] + 5, pos[3 * li + 2]);
      tags.push({ key: true, el: ctx.tag('<b>The live strategy</b> <i>its path · ' + H.int(live.length) + ' findings</i>', '#8DFFB4'), p: lp.clone(), local: lp, hide: true });
    }

    /* day-1220: the comet of what was learned this week: circles the rim on a tilted orbit, a fading tail behind it */
    const NT = 48, tp = new Float32Array(NT * 3), ta = new Float32Array(NT), cHead = new THREE.Vector3();
    for (let k = 0; k < NT; k++) ta[k] = Math.pow(1 - k / NT, 1.6);
    const tg = new THREE.BufferGeometry(); tg.setAttribute('position', new THREE.BufferAttribute(tp, 3)); tg.setAttribute('a', new THREE.BufferAttribute(ta, 1));
    const tU = { uPx: U.uPx, uA: { value: 0 } };
    const tail = new THREE.Points(tg, new THREE.ShaderMaterial({ uniforms: tU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'attribute float a; uniform float uPx; varying float vA; void main(){ vA = a; vec4 mv = modelViewMatrix * vec4(position,1.0); gl_PointSize = uPx * (2.0 + 9.0 * a) * (190.0 / -mv.z); gl_Position = projectionMatrix * mv; }',
      fragmentShader: 'uniform float uA; varying float vA; void main(){ vec2 d = gl_PointCoord - 0.5; float r = dot(d, d) * 4.0; if (r > 1.0) discard; float a = exp(-r * 4.0) * vA * uA; gl_FragColor = vec4(mix(vec3(0.42, 0.95, 0.85), vec3(1.0), vA) * a, a); }' }));
    tail.frustumCulled = false; if (week.length) scene.add(tail);
    const head = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xe8fffa, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    head.scale.setScalar(6); if (week.length) scene.add(head);
    const cometAt = (t, out) => { const a = t * 0.16 + 1.2; return out.set(Math.cos(a) * RMAX * 0.92, 12 + Math.sin(a * 2.0) * 6, Math.sin(a) * RMAX * 0.8); };
    let tailInit = false;
    const runComet = (t) => {
      cometAt(t, cHead); head.position.copy(cHead);
      if (!tailInit) { for (let k = 0; k < NT; k++) { cometAt(t - k * 0.05, _p); tp[3 * k] = _p.x; tp[3 * k + 1] = _p.y; tp[3 * k + 2] = _p.z; } tailInit = true; }
      else { tp.copyWithin(3, 0, (NT - 1) * 3); tp[0] = cHead.x; tp[1] = cHead.y; tp[2] = cHead.z; }
      tg.attributes.position.needsUpdate = true;
    };
    const cometTag = week.length ? { key: true, el: ctx.tag('<b>' + (week.some((w) => !w.older) ? 'Learned this week' : 'Newest findings') + '</b> <i>tap the comet</i>', '#BFFFF2'), p: new THREE.Vector3(), hide: true } : null;
    if (cometTag) tags.push(cometTag);

    /* labels: each arm at its newest end, the core */
    armEnd.forEach((a, i) => {
      if (!a) return;
      const ang = a.th, p = new THREE.Vector3(Math.cos(ang) * (a.r + 4), 2, Math.sin(ang) * (a.r + 4));
      tags.push({ el: ctx.tag('<b>' + ARMNAME[i] + '</b> <i>' + H.int(armN[i]) + '</i>', hex([COL.research, COL.trade, COL.day][i])), p, local: p.clone(), hide: true });
    });
    const coreN = keep.filter((n) => n.t == null || ARM[n.k] === undefined).length;
    tags.push({ el: ctx.tag('<b>Core</b> <i>rules · lessons · strategies · ' + H.int(coreN) + '</i>', '#E0F3FF'), p: new THREE.Vector3(0, 9, 0), local: new THREE.Vector3(0, 9, 0), hide: true });

    /* day-1219-hubplus: tap a star for its note (titles with a bot name or an account word are not shown: the card says what kind it is) */
    const KIND = { research: 'Research note', decide: 'Decision', trade: 'Backtest trade', day: 'Day note', week: 'Week note', month: 'Month note', hub: 'Hub', strategy: 'Strategy',
      lesson: 'Lesson', rule: 'Rule', family: 'Research family', news: 'News', app: 'App' };
    const gist = (x) => { x = String(x || '').replace(/[·•]/g, ' ').replace(/\s+/g, ' ').trim(); if (!x || /…/.test(x.slice(0, 180)) && !/[.!?]/.test(x.slice(0, 180))) return ''; x = x.replace(/….*$/, ''); if (x.length > 180) { const c = x.slice(0, 180), k = c.lastIndexOf('. '); x = k > 40 ? c.slice(0, k + 1) : ''; } return x; };
    const picks = () => {
      gal.updateMatrixWorld(); const out = [];
      for (let i = 0; i < N; i++) {
        const n = keep[i]; if (U.uGrow.value < fa[i]) continue;
        if (n.f) {
          const f = n.f, ix = i;
          out.push({ at: () => _p.set(pos[3 * ix], pos[3 * ix + 1], pos[3 * ix + 2]).applyMatrix4(gal.matrixWorld), kick: VKICK[f.v] || 'Research note', color: hex(VCOL[f.v] || 0x8fa3b8),
            title: (ctx.safe ? ctx.safe(f.t) : f.t) || 'Research note' + (f.d ? ' · ' + H.md(f.d) : ''),
            rows: [['Date', f.d ? H.md(f.d) + ' ' + f.d.slice(0, 4) : 'no date'], ['Verdict', VWORD[f.v] || 'Note'], ['Links', H.int(n.deg)]].concat(liveSet.has(i) ? [['Path', 'behind the live strategy']] : []),
            note: f.s || '' });
          continue;
        }
        const ix = i; out.push({ at: () => _p.set(pos[3 * ix], pos[3 * ix + 1], pos[3 * ix + 2]).applyMatrix4(gal.matrixWorld), kick: KIND[n.k] || 'Note',
          title: (ctx.safe || ((x) => (/\$|account|balance|profit|\b(LIT|ATLAS)\b/i.test(x || "") ? null : x)))(n.name) || (KIND[n.k] || 'Note') + (n.t != null ? ' · ' + H.md(new Date(n.t).toISOString()) : ''), color: hex(COL[n.k] || 0xc8d0dc),
          rows: [['Date', n.t != null ? H.md(new Date(n.t).toISOString()) + ' ' + new Date(n.t).getUTCFullYear() : 'core (no date)'], ['Links', H.int(n.deg)], ['Arm', ARM[n.k] !== undefined ? ARMNAME[ARM[n.k]] : 'Core']],
          note: (ctx.safe || ((x) => (/\$|account|balance|profit|\b(LIT|ATLAS)\b/i.test(x || "") ? null : x)))(gist(n.sum)) || '' });
      }
      if (week.length && U.uGrow.value > 1) out.push({ at: () => head.position, kick: week.some((w) => !w.older) ? 'Learned this week' : 'Newest findings', color: '#BFFFF2',
        title: week[0].t, rows: week.slice(0, 5).map((w) => [H.md(w.d) + (w.older ? '' : ' · new'), w.t]), note: week[0].s || '' });
      return out;
    };

    /* day-1220: search: typing lights the matching stars (the rest dim); a result opens its card */
    const sIn = document.getElementById('brQ'), sRes = document.getElementById('brRes'), sOut = document.querySelector('[data-k="found"]');
    const txt = keep.map((n) => ((n.f ? (n.f.t || '') + ' ' + (n.f.s || '') : '') + ' ' + ((ctx.safe || ((x) => x))(n.name) || '') + ' ' + (n.f || (ctx.safe || ((x) => x))(n.sum) ? (ctx.safe || ((x) => x))(gist(n.sum)) || '' : '')).toLowerCase());
    // hubs/brain.html?note=<write-up name> (JARVIS's research answers, q-links 12-26): that one star lights up and its row opens the card
    const want = (/[?&]note=([\w.%-]+)/.exec(location.search) || [])[1], only = want == null ? -1 : keep.findIndex((n) => n.k === 'research' && n.name === want);
    let asked = only >= 0;
    const doSearch = () => {
      const q = String(sIn.value || '').trim().toLowerCase();
      sRes.textContent = '';
      if (q.length < 2 && !asked) { hl.set(hl0); U.uSearch.value = 0; hlA.needsUpdate = true; if (sOut) sOut.textContent = ''; sRes.hidden = true; ctx.redraw(); return; }
      const hits = [];
      for (let i = 0; i < N; i++) { const on = asked ? i === only : txt[i].includes(q); hl[i] = on ? 1 : 0; if (on) hits.push(i); }
      hlA.needsUpdate = true; U.uSearch.value = 1;
      if (sOut) sOut.textContent = hits.length ? H.int(hits.length) + (hits.length === 1 ? ' star' : ' stars') : 'nothing found';
      hits.sort((a, b) => (keep[b].f ? 1 : 0) - (keep[a].f ? 1 : 0) || (keep[b].t || 0) - (keep[a].t || 0));
      for (const i of hits.slice(0, 4)) {
        const n = keep[i], t = n.f ? n.f.t || 'Research note' : (ctx.safe || ((x) => x))(n.name) || 'Note';
        const b = document.createElement('button'); b.type = 'button'; b.className = 'br-hit';
        const dot = document.createElement('i'); dot.style.background = hex(n.f ? VCOL[n.f.v] : COL[n.k] || 0xc8d0dc);
        const tt = document.createElement('span'); tt.textContent = t; const dd = document.createElement('small'); dd.textContent = n.t != null ? H.md(new Date(n.t).toISOString()) : '';
        b.append(dot, tt, dd);
        b.addEventListener('click', () => { gal.updateMatrixWorld(); _p.set(pos[3 * i], pos[3 * i + 1], pos[3 * i + 2]).applyMatrix4(gal.matrixWorld).project(camera);
          if (window.HUB && window.HUB.tapAt) window.HUB.tapAt((_p.x * 0.5 + 0.5) * innerWidth, (-_p.y * 0.5 + 0.5) * innerHeight); });
        sRes.appendChild(b);
      }
      sRes.hidden = !hits.length; ctx.redraw();
    };
    if (sIn && sRes) { sIn.addEventListener('input', () => { asked = false; doSearch(); }); if (asked) { doSearch(); const m = document.querySelector('.hub-more[aria-expanded="false"]'); if (m) m.click(); } sIn.form && sIn.form.addEventListener('submit', (ev) => { ev.preventDefault(); const f = sRes.querySelector('button'); if (f) f.click(); }); }

    return filmed({
      scene, camera, target: new THREE.Vector3(0, 0, 0), tags, picks,
      resize: (w, h, dpr) => { U.uPx.value = dpr * Math.min(1.4, Math.max(0.8, h / 800)); },
      update(t, dt) {
        U.uT.value = t; U.uGrow.value = H.ease(t / 3.6) * 1.06;
        lm.opacity = H.smooth(2.4, 4.2, t); gasU.uA.value = H.smooth(0.2, 2.6, t);
        gal.rotation.y = -t * 0.018;
        if (path) { pathU.uT.value = t; pathU.uA.value = H.smooth(3.6, 5.0, t); for (let k = 0; k < pathSprites.length; k++) pathSprites[k].material.opacity = 0.5 * pathU.uA.value; }
        if (week.length) { runComet(t); const ca = H.smooth(4.0, 5.2, t); tU.uA.value = ca; head.material.opacity = ca; cometTag.p.copy(head.position).y += 5; }
        for (let k = 0; k < tags.length; k++) { const g = tags[k]; if (g.local) g.p.copy(g.local).applyMatrix4(gal.matrixWorld); g.hide = t < 3.4; }
      },
    }, { redraw: ctx.redraw, dist: 150, hw: 58, hh: 56 });
  },
};
boot(hub);
