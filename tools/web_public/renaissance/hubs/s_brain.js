/* Hub 04 · Research galaxy (day-1218-hubs). The research memory graph (renaissance/kgraph.json, the vault notes and their links) as a
 * spiral galaxy, on purpose unlike the Brain view sphere (brainview.html): every star is a note, placed by its DATE along one of three arms
 * (research write-ups and decisions; backtest trades; days, weeks and months), oldest near the core, newest at the rim; notes without a
 * date (hubs, strategies, rules, lessons, research families, news, apps) are the bright core. Lines are the real links. The stars arrive in
 * date order when the hub opens (the memory building up). Look: deep space, ice cyan, coral, white core. The account notes are left out. */
import { boot, json, put, H, THREE } from './hubs.js?v=5';

const ARM = { research: 0, decide: 0, trade: 1, day: 2, week: 2, month: 2 };
const COL = { research: 0x5fe1ff, decide: 0xc6ff5a, trade: 0xff8a6b, day: 0x9db8ff, week: 0xd9e4ff, month: 0xffffff,
  hub: 0xe0f3ff, strategy: 0x6bc4ff, lesson: 0x7cf0c8, rule: 0x7cf0c8, family: 0x5fe1ff, news: 0xffb86b, app: 0xc8d0dc };
const ARMNAME = ['Research + decisions', 'Backtest trades', 'Days and weeks'];
const RMAX = 62, RMIN = 7;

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
  bloom: { strength: 0.95, radius: 0.6, threshold: 0.3 },
  orbit: { yaw: 0.2, pitch: 0.78, dist: 150, minPitch: 0.15, maxPitch: 1.45, drift: 0.12 },
  scout: { prefer: /revenue|margin/i },
  one({ keep }) {                                           // day-1219-hubplus: today in one line
    const ts = keep.map((n) => n.t).filter((t) => t != null && t <= Date.now()); if (!ts.length) return '';
    const t1 = Math.max(...ts), wk = keep.filter((n) => n.t != null && n.t > t1 - 7 * 864e5 && n.t <= t1), by = {};
    wk.forEach((n) => { const a = ARM[n.k]; if (a !== undefined) by[a] = (by[a] || 0) + 1; });
    const top = Object.entries(by).sort((a, b) => b[1] - a[1])[0];
    return H.int(wk.length) + ' notes added in the week to ' + H.md(new Date(t1).toISOString()) + (top ? ', most on the ' + ARMNAME[+top[0]].toLowerCase() + ' arm' : '') + '; the rim is the newest memory, the core the rules it keeps.';
  },
  async data() {
    const g = await json('../kgraph.json');
    if (!g || !g.n || !g.n.length) throw new Error('renaissance/kgraph.json has no notes');
    const keys = g.g.map((x) => x[0]), skip = keys.indexOf('account');
    const keep = [], map = new Int32Array(g.n.length).fill(-1);
    g.n.forEach((row, i) => { if (row[2] !== skip) { map[i] = keep.length; keep.push({ k: keys[row[2]] || 'app', deg: row[3] || 0, t: when(row), name: row[0], sum: row[6] }); } });
    const e = []; for (let k = 0; k + 1 < g.e.length; k += 2) { const a = map[g.e[k]], b = map[g.e[k + 1]]; if (a >= 0 && b >= 0) e.push(a, b); }
    return { g, keep, e };
  },
  text({ g, keep, e }) {
    put('asof', 'updated ' + H.md(g.asof));
    put('big', H.int(keep.length)); put('links', H.int(e.length / 2));
    put('research', H.int(keep.filter((n) => n.k === 'research').length));
    const ts = keep.map((n) => n.t).filter((t) => t != null), a = new Date(Math.min(...ts)), b = new Date(Math.max(...ts));
    put('span', ts.length ? H.MON[a.getUTCMonth()] + ' ' + a.getUTCFullYear() + ' – ' + H.MON[b.getUTCMonth()] + ' ' + b.getUTCFullYear() : '—');
  },
  build(ctx, { keep, e }) {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, 1, 0.5, 3000);
    const N = keep.length, rnd = H.rng(20261218), pos = new Float32Array(N * 3), col = new Float32Array(N * 3), size = new Float32Array(N), fa = new Float32Array(N);
    const ts = keep.map((n) => n.t).filter((t) => t != null), t0 = Math.min(...ts), t1 = Math.max(...ts);
    const gauss = () => { let u = 0; for (let i = 0; i < 3; i++) u += rnd(); return (u - 1.5) / 1.5; };
    const c = new THREE.Color(), armEnd = [null, null, null], armN = [0, 0, 0];
    keep.forEach((n, i) => {
      const arm = ARM[n.k];
      if (n.t != null && arm !== undefined) {
        const f = (n.t - t0) / Math.max(1, t1 - t0), r = RMIN + (RMAX - RMIN) * f, th = arm * (Math.PI * 2 / 3) + f * Math.PI * 1.6;
        const w = 1.0 + 3.0 * f, off = gauss() * w, ang = th + gauss() * 0.04;
        pos[3 * i] = Math.cos(ang) * (r + off); pos[3 * i + 2] = Math.sin(ang) * (r + off); pos[3 * i + 1] = gauss() * (0.6 + 1.6 * (1 - f));
        fa[i] = 0.08 + 0.9 * f; armN[arm]++;
        if (!armEnd[arm] || f > armEnd[arm].f) armEnd[arm] = { f, th, r };
      } else {
        const u = rnd() * 2 - 1, ph = rnd() * Math.PI * 2, rr = 7 * Math.pow(rnd(), 1.6), s = Math.sqrt(1 - u * u);
        pos[3 * i] = Math.cos(ph) * s * rr; pos[3 * i + 1] = u * rr * 0.55; pos[3 * i + 2] = Math.sin(ph) * s * rr; fa[i] = rnd() * 0.06;
      }
      c.set(COL[n.k] || 0xc8d0dc); col[3 * i] = c.r; col[3 * i + 1] = c.g; col[3 * i + 2] = c.b;
      size[i] = 1.6 + Math.log2(1 + n.deg) * 0.85;
    });
    const gal = new THREE.Group(); scene.add(gal);

    /* the stars: soft cores, bigger for notes with more links; they arrive in date order */
    const sg = new THREE.BufferGeometry();
    sg.setAttribute('position', new THREE.BufferAttribute(pos, 3)); sg.setAttribute('color', new THREE.BufferAttribute(col, 3));
    sg.setAttribute('size', new THREE.BufferAttribute(size, 1)); sg.setAttribute('f', new THREE.BufferAttribute(fa, 1));
    const U = { uGrow: { value: 0 }, uPx: { value: 1 }, uT: { value: 0 } };
    const stars = new THREE.Points(sg, new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true,
      vertexShader: `attribute float size; attribute float f; uniform float uGrow; uniform float uPx; uniform float uT; varying vec3 vC; varying float vA;
        void main(){ vC = color; vA = smoothstep(f - 0.04, f + 0.01, uGrow); vec4 mv = modelViewMatrix * vec4(position, 1.0);
          float tw = 0.85 + 0.15 * sin(uT * 1.7 + position.x * 0.9 + position.z * 0.7);
          gl_PointSize = size * uPx * tw * (190.0 / -mv.z) * (0.4 + 0.6 * vA); gl_Position = projectionMatrix * mv; }`,
      fragmentShader: `varying vec3 vC; varying float vA; void main(){ vec2 d = gl_PointCoord - 0.5; float r = length(d) * 2.0; if (r > 1.0) discard;
          float a = exp(-r * r * 5.0) + 0.6 * exp(-r * r * 40.0); gl_FragColor = vec4(mix(vC, vec3(1.0), 0.35 * exp(-r * r * 30.0)) * a * vA, a * vA); }`,
    }));
    gal.add(stars);

    /* the links: faint, fading with length (local filaments bright, long spans almost gone) */
    const ne = e.length / 2, lp = new Float32Array(ne * 6), lc = new Float32Array(ne * 6);
    for (let k = 0; k < ne; k++) {
      const a = e[2 * k], b = e[2 * k + 1];
      const dx = pos[3 * a] - pos[3 * b], dy = pos[3 * a + 1] - pos[3 * b + 1], dz = pos[3 * a + 2] - pos[3 * b + 2], L = Math.sqrt(dx * dx + dy * dy + dz * dz);
      const al = 0.2 * Math.exp(-L / 9) + 0.0035;
      lp.set([pos[3 * a], pos[3 * a + 1], pos[3 * a + 2], pos[3 * b], pos[3 * b + 1], pos[3 * b + 2]], 6 * k);
      lc.set([col[3 * a] * al, col[3 * a + 1] * al, col[3 * a + 2] * al, col[3 * b] * al, col[3 * b + 1] * al, col[3 * b + 2] * al], 6 * k);
    }
    const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.BufferAttribute(lp, 3)); lg.setAttribute('color', new THREE.BufferAttribute(lc, 3));
    const lm = new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    gal.add(new THREE.LineSegments(lg, lm));

    /* day-1219: thought sparks: points of light running along real links (short local links first), each one then jumps to a link of
       the note it reached, so the memory looks like it is being read */
    const NS = ctx.lite ? 36 : 80, sr = H.rng(4), adj = new Map();
    for (let k = 0; k < ne; k++) { const a = e[2 * k], b = e[2 * k + 1]; if (!adj.has(a)) adj.set(a, []); if (!adj.has(b)) adj.set(b, []); adj.get(a).push(b); adj.get(b).push(a); }
    const nodes = [...adj.keys()], sp = new Float32Array(NS * 3), sc = new Float32Array(NS * 3);
    const sparks = [...Array(NS)].map(() => { const a = nodes[Math.floor(sr() * nodes.length)] ?? 0; const nb = adj.get(a) || [a]; return { a, b: nb[Math.floor(sr() * nb.length)], f: sr(), v: 0.5 + sr() * 0.9 }; });
    const spg = new THREE.BufferGeometry(); spg.setAttribute('position', new THREE.BufferAttribute(sp, 3)); spg.setAttribute('color', new THREE.BufferAttribute(sc, 3));
    const spm = new THREE.PointsMaterial({ size: 6.0, map: ctx.glowTexture(64), vertexColors: true, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    if (nodes.length) gal.add(new THREE.Points(spg, spm));
    const runSparks = (dt) => {
      for (let i = 0; i < NS; i++) {
        const s0 = sparks[i]; s0.f += dt * s0.v;
        if (s0.f >= 1) { s0.f = 0; s0.a = s0.b; const nb = adj.get(s0.a) || [s0.a]; s0.b = nb[Math.floor(sr() * nb.length)]; }
        const a = s0.a, b = s0.b, f = s0.f, g = Math.sin(f * Math.PI);
        sp[3 * i] = pos[3 * a] + (pos[3 * b] - pos[3 * a]) * f; sp[3 * i + 1] = pos[3 * a + 1] + (pos[3 * b + 1] - pos[3 * a + 1]) * f; sp[3 * i + 2] = pos[3 * a + 2] + (pos[3 * b + 2] - pos[3 * a + 2]) * f;
        sc[3 * i] = (0.5 + 0.5 * col[3 * b]) * g; sc[3 * i + 1] = (0.5 + 0.5 * col[3 * b + 1]) * g; sc[3 * i + 2] = (0.5 + 0.5 * col[3 * b + 2]) * g;
      }
      spg.attributes.position.needsUpdate = true; spg.attributes.color.needsUpdate = true;
    };

    /* the core's glow and a thin haze in the disc plane (light, not data) */
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(256, 0.08), color: 0xfff1e0, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    glow.scale.setScalar(46); gal.add(glow);
    const haze = new THREE.Mesh(new THREE.CircleGeometry(RMAX * 1.15, 96), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uA: { value: 0 } },
      vertexShader: 'varying vec2 vU; void main(){ vU = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `uniform float uA; varying vec2 vU; void main(){ float r = length(vU) / ${(RMAX * 1.15).toFixed(1)};
        float a = exp(-r * r * 6.0) * 0.10 + exp(-r * r * 60.0) * 0.12; gl_FragColor = vec4(vec3(0.35, 0.62, 0.9) * a * uA, 1.0); }`,
    }));
    haze.rotation.x = -Math.PI / 2; gal.add(haze);

    /* far stars behind everything (decoration, never counted: the caption counts notes only) */
    const NB = 900, bp = new Float32Array(NB * 3), r2 = H.rng(9);
    for (let i = 0; i < NB; i++) { const u = r2() * 2 - 1, ph = r2() * Math.PI * 2, s = Math.sqrt(1 - u * u), R = 700 + r2() * 300; bp[3 * i] = Math.cos(ph) * s * R; bp[3 * i + 1] = u * R; bp[3 * i + 2] = Math.sin(ph) * s * R; }
    const bg = new THREE.BufferGeometry(); bg.setAttribute('position', new THREE.BufferAttribute(bp, 3));
    scene.add(new THREE.Points(bg, new THREE.PointsMaterial({ size: 1.4, sizeAttenuation: false, color: 0x6f7c8f, transparent: true, opacity: 0.55, depthWrite: false })));

    /* labels: each arm at its newest end, the core */
    const tags = [], hex = (k) => '#' + new THREE.Color(k).getHexString();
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
    const _p = new THREE.Vector3();
    const gist = (x) => { x = String(x || '').replace(/[·•]/g, ' ').replace(/\s+/g, ' ').trim(); if (!x || /…/.test(x.slice(0, 180)) && !/[.!?]/.test(x.slice(0, 180))) return ''; x = x.replace(/….*$/, ''); if (x.length > 180) { const c = x.slice(0, 180), k = c.lastIndexOf('. '); x = k > 40 ? c.slice(0, k + 1) : ''; } return x; };
    const picks = () => {
      gal.updateMatrixWorld(); const out = [];
      for (let i = 0; i < N; i++) {
        const n = keep[i]; if (U.uGrow.value < fa[i]) continue;
        const ix = i; out.push({ at: () => _p.set(pos[3 * ix], pos[3 * ix + 1], pos[3 * ix + 2]).applyMatrix4(gal.matrixWorld), kick: KIND[n.k] || 'Note',
          title: (ctx.safe || ((x) => (/\$|account|balance|profit|\b(LIT|ATLAS)\b/i.test(x || "") ? null : x)))(n.name) || (KIND[n.k] || 'Note') + (n.t != null ? ' · ' + H.md(new Date(n.t).toISOString()) : ''), color: hex(COL[n.k] || 0xc8d0dc),
          rows: [['Date', n.t != null ? H.md(new Date(n.t).toISOString()) + ' ' + new Date(n.t).getUTCFullYear() : 'core (no date)'], ['Links', H.int(n.deg)], ['Arm', ARM[n.k] !== undefined ? ARMNAME[ARM[n.k]] : 'Core']],
          note: (ctx.safe || ((x) => (/\$|account|balance|profit|\b(LIT|ATLAS)\b/i.test(x || "") ? null : x)))(gist(n.sum)) || '' });
      }
      return out;
    };

    return {
      scene, camera, target: new THREE.Vector3(0, 0, 0), tags, picks,
      fit: (a) => (a < 0.7 ? 1.32 : a < 1.1 ? 1.0 : 0.8),
      shift: (a) => (a < 0.8 ? 0.14 : 0),
      resize: (w, h, dpr) => { U.uPx.value = dpr * Math.min(1.4, Math.max(0.8, h / 800)); },
      update(t, dt) {
        U.uT.value = t; U.uGrow.value = H.ease(t / 3.6) * 1.06;
        if (nodes.length) { spm.opacity = H.smooth(3.0, 4.4, t); runSparks(dt || (ctx.still ? 0 : 0.016)); }
        lm.opacity = H.smooth(2.4, 4.2, t); glow.material.opacity = 0.16 * H.smooth(0.2, 1.6, t); haze.material.uniforms.uA.value = H.smooth(0.5, 2.5, t);
        gal.rotation.y = -t * 0.018;
        for (const g of tags) { g.p.copy(g.local).applyMatrix4(gal.matrixWorld); g.hide = t < 3.4; }
      },
    };
  },
};
boot(hub);
