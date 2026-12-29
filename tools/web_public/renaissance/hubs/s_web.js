/* Data hub · The web (d-web, wave 12-26). NQ hangs in the middle of a spider web at night; twelve markets hold the outer ends of its threads.
 * One thread = the correlation of the two markets' daily moves over the last 60 sessions (nq/hubs/web.json, tools/hubs/web_build.py):
 *   straight, thick, lit = tied; hanging, thin, grey = slack. Ice blue = moves with NQ, coral = moves against it.
 *   dew on a thread = its strength (one drop per 5 points of tie). Tight threads really pull: NQ sits off-centre toward them.
 *   the cross threads are the ties between neighbours, by the same rule.
 * The slider walks five years, one picture a week. A tap plucks the thread. Threads move only when the data or a finger moves them. */
import { boot, json, put, H, THREE } from './hubs.js?v=11';
import { studio, Grade, backdrop } from './film.js?v=1';
import { COL, HEX, day, list, reach, jumps } from './wm.js?v=1';

const R = 5.6, N = 12, RINGS = [0.24, 0.4, 0.56, 0.71, 0.85, 0.97], TAU = Math.PI * 2;
const kind = (r, slack) => (r == null || Math.abs(r) < slack ? 'n' : r > 0 ? 'w' : 'a');
const say = (r, slack) => (r == null ? 'no data yet' : Math.abs(r) < slack ? 'slack, ' + Math.abs(r) + ' of 100' : Math.abs(r) + ' of 100, ' + (r > 0 ? 'with NQ' : 'against NQ'));
const short = (r, slack) => Math.abs(r) + (Math.abs(r) < slack ? ' slack' : r > 0 ? ' with' : ' against');
let goTo = null;

const hub = {
  id: 'web', still: 6, clear: 0x010306,
  bloom: { strength: 0, radius: 0.5, threshold: 1 },
  orbit: { yaw: 0, pitch: 0.04, dist: 26, minPitch: -0.7, maxPitch: 0.9, drift: 0.16 },
  oneK: 'Now',
  one: ({ w }) => w.headline,
  async data() {
    const w = await json('../../nq/hubs/web.json');
    if (!w || !w.frames || w.frames.length < 10 || (w.markets || []).length !== N) throw new Error('nq/hubs/web.json is not complete');
    return { w };
  },
  text({ w }) {
    const p = w.pull[w.pull.length - 1], more = w.pull.filter((x) => x != null && x <= p).length / w.pull.filter((x) => x != null).length;
    put('span', 'Daily moves, last ' + w.win + ' sessions, to ' + day(H, w.asof));
    put('big', String(p)); put('bigK', 'average tie of 100, to ' + H.md(w.asof));
    const by = {}; w.markets.forEach((m) => { by[m.k] = m; });
    const odd = by[w.odd], flip = Math.sign(odd.r) !== Math.sign(odd.was) && Math.abs(odd.was) >= w.slack && Math.abs(odd.r) >= w.slack;
    const loose = w.markets.filter((m) => m.hold != null && m.hold < 50).map((m) => m.s);
    put('means', 'NQ is tied to these markets more tightly than in ' + Math.round(more * 100) + '% of weeks since ' + w.first.slice(0, 4) + '. Tight threads mean most markets have been moving on the same days, so a big day in one is rarely alone. '
      + 'The thread that changed most is the ' + low(odd.n) + ': ' + say(odd.r, w.slack) + ' now' + (flip ? ', and three months ago it pulled the other way' : '') + '. '
      + (loose.length ? 'Threads that rarely last (gone or turned three months later more than half the time): ' + loose.join(', ') + '. Do not build a habit on those.' : ''));
    const q = w.month, pc = (x) => Math.round(100 * x.up / Math.max(1, x.n));
    if (q && q.p_up != null) put('month', (q.p_up < 0.05 || q.p_rng < 0.05 ? 'Yes, a little. ' : 'No. ') + 'In the month after a tight web NQ rose ' + q.tight.up + ' of ' + q.tight.n + ' times, after a loose web ' + q.loose.up + ' of ' + q.loose.n + ' (' + pc(q.tight) + '% and ' + pc(q.loose) + '%). Its daily range was ' + Math.round(q.tight.rng * 100) + '% and ' + Math.round(q.loose.rng * 100) + '% of what it had been.' + (q.p_up < 0.05 || q.p_rng < 0.05 ? '' : ' With so few months, that is not proof of anything.'));
    put('cant', 'A thread says two markets moved on the same days. It cannot tell which one moved first, why, or what NQ does tomorrow. Below ' + w.slack + ' of 100 a tie can be plain chance, so it is drawn slack. The dollar and the yen are noon prices and oil is an afternoon price, so their real ties are a little stronger than shown.');
    put('src', 'Source: ' + w.source + '. Junk bonds start in ' + by.hy.since.slice(0, 4) + ' and are left out of the average tie. Built ' + day(H, w.built.slice(0, 10)) + '.');
    list(w.markets.map((m, i) => ({ i, n: m.n, f: (m.r || 0) / 100, c: kind(m.r, w.slack), t: String(Math.abs(m.r || 0)), say: say(m.r, w.slack) })).sort((a, b) => Math.abs(b.f) - Math.abs(a.f)),
      (r) => reach((prep) => (prep ? 0 : goTo && goTo(r.i))));
  },
  build(ctx, { w }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, 0.1, 400), F = w.frames, slack = w.slack;
    backdrop(scene, 0x03080f, 0x010203);
    const env = studio(ctx.renderer, { keyK: 10, rim: 0xbfe2ff, rimK: 9, fill: 0x6fa8ff, fillK: 1.2, room: 0x04070c }); scene.environment = env;
    /* moonlight behind the web: one soft pool, still */
    const moon = new THREE.Mesh(new THREE.PlaneGeometry(26, 26), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec2 u; void main(){ u = uv - 0.5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'varying vec2 u; void main(){ float d = length(u) * 2.0; float a = pow(max(0.0, 1.0 - d), 2.4); gl_FragColor = vec4(vec3(0.016, 0.040, 0.075) * a, a); }' }));
    moon.position.set(0, 0.5, -7); scene.add(moon);

    /* state: r[0..11] threads, r[12..23] cross ties; every value glides to the chosen week */
    const want = new Float32Array(24), cur = new Float32Array(24), have = new Float32Array(24);
    const setWeek = (i) => { const f = F[i]; for (let k = 0; k < 12; k++) { want[k] = (f[1][k] || 0) / 100; want[12 + k] = (f[2][k] || 0) / 100; have[k] = f[1][k] == null ? 0 : 1; have[12 + k] = f[2][k] == null ? 0 : 1; } };
    const ang = (i) => TAU / 4 - (i + 0.5) / N * TAU, dir = [...Array(N)].map((_, i) => new THREE.Vector3(Math.cos(ang(i)), Math.sin(ang(i)), 0));
    const anchor = dir.map((d, i) => new THREE.Vector3(d.x * R * 0.95, d.y * R * 1.22, ((i % 3) - 1) * 0.45)), core = new THREE.Vector3(0, 0, 0.9), pluck = new Float32Array(12), pluckT = new Float32Array(12).fill(-9);

    /* all threads: one tube, instanced; a thread = its two ends + the vector of its belly */
    const NT = N + N * RINGS.length, SEG = ctx.lite ? 18 : 30, SIDES = 6, g = new THREE.InstancedBufferGeometry(), P = [], I = [];
    for (let s = 0; s <= SEG; s++) for (let k = 0; k < SIDES; k++) P.push(s / SEG, k / SIDES * TAU, 0);
    for (let s = 0; s < SEG; s++) for (let k = 0; k < SIDES; k++) { const a = s * SIDES + k, b = s * SIDES + (k + 1) % SIDES; I.push(a, a + SIDES, b, b, a + SIDES, b + SIDES); }
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.instanceCount = NT;
    const at = {}; for (const [n, k] of [['iA', 3], ['iB', 3], ['iV', 3], ['iC', 4], ['iW', 2]]) { at[n] = new THREE.InstancedBufferAttribute(new Float32Array(NT * k), k); at[n].setUsage(THREE.DynamicDrawUsage); g.setAttribute(n, at[n]); }
    const U = { uT: { value: 0 }, uIn: { value: 0 } };
    const silk = new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false,
      vertexShader: `attribute vec3 iA; attribute vec3 iB; attribute vec3 iV; attribute vec4 iC; attribute vec2 iW; varying vec3 vN; varying vec3 vE; varying vec4 vC; varying float vS; varying float vRing;
        uniform float uT;
        void main(){ float s = position.x; vec3 d = iB - iA; vec3 p = iA + d * s + iV * 4.0 * s * (1.0 - s); vec3 t = normalize(d + iV * 4.0 * (1.0 - 2.0 * s) + vec3(1e-5));
          p.z += iW.y * sin(3.14159 * s) * sin(uT * 34.0 - s * 5.0);
          vec3 u = normalize(cross(t, vec3(0.13, 0.2, 1.0))), v = cross(t, u); vec3 n = u * cos(position.y) + v * sin(position.y);
          vec4 m = modelViewMatrix * vec4(p + n * iW.x, 1.0); vN = normalMatrix * n; vE = -m.xyz; vC = iC; vS = s; vRing = length(p.xy);
          gl_Position = projectionMatrix * m; }`,
      fragmentShader: `varying vec3 vN; varying vec3 vE; varying vec4 vC; varying float vS; varying float vRing; uniform float uIn;
        void main(){ vec3 n = normalize(vN), e = normalize(vE); vec3 l = normalize(vec3(-0.5, 0.8, 0.45)); float h = pow(max(dot(n, normalize(l + e)), 0.0), 26.0), k = 0.45 + 0.55 * max(dot(n, l), 0.0);
          float a = vC.a * smoothstep(0.0, 0.6, uIn * 7.0 - vRing); if (a < 0.004) discard;
          gl_FragColor = vec4(vC.rgb * k + vec3(0.75, 0.9, 1.0) * h * 0.7 * vC.a, a); }`,
    });
    const threads = new THREE.Mesh(g, silk); threads.frustumCulled = false; threads.renderOrder = 2; scene.add(threads);

    /* dew */
    const PER = 20, ND = N * PER + N * RINGS.length * 3;
    const dewM = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.06, metalness: 0.55 });
    dewM.onBeforeCompile = (q) => { q.fragmentShader = q.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\nfloat fr = pow(1.0 - max(dot(normalize(vNormal), normalize(vViewPosition)), 0.0), 2.0); totalEmissiveRadiance += diffuseColor.rgb * (0.10 + 0.9 * fr);'); };
    const dew = new THREE.InstancedMesh(new THREE.SphereGeometry(1, ctx.lite ? 10 : 16, ctx.lite ? 8 : 12), dewM, ND); dew.frustumCulled = false; dew.instanceMatrix.setUsage(THREE.DynamicDrawUsage); scene.add(dew);
    dew.setColorAt(0, new THREE.Color(1, 1, 1));
    /* the ends: twelve glass beads, and NQ */
    const bead = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 28, 20), dewM, N); bead.frustumCulled = false; bead.setColorAt(0, new THREE.Color(1, 1, 1)); scene.add(bead);
    const nq = new THREE.Mesh(new THREE.SphereGeometry(0.46, 48, 32), new THREE.MeshPhysicalMaterial({ color: 0xdff1ff, roughness: 0.04, metalness: 0.2, clearcoat: 1, emissive: 0x2a6fa8, emissiveIntensity: 0.55 })); scene.add(nq);
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(128, 0.05), color: 0x2f7fc0, transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false })); halo.scale.setScalar(3.4); halo.renderOrder = 1; nq.add(halo);
    const key = new THREE.DirectionalLight(0xdcecff, 1.6); key.position.set(-5, 8, 6); scene.add(key);

    const m4 = new THREE.Matrix4(), col = new THREE.Color(), a = new THREE.Vector3(), b = new THREE.Vector3(), v = new THREE.Vector3(), q = new THREE.Vector3(), sag = [...Array(N)].map(() => new THREE.Vector3());
    const rnd = H.rng(12), dewR = [...Array(ND)].map(() => 0.75 + rnd() * 0.5);
    const on = (i, s, out) => out.copy(core).lerp(anchor[i], s).addScaledVector(sag[i], 4 * s * (1 - s));
    const set = (n, i, x) => { const c = at[n]; x.forEach((y, k) => { c.array[i * c.itemSize + k] = y; }); };
    const paint = (r, ok) => { const s = H.smooth(slack / 100 - 0.08, slack / 100 + 0.1, Math.abs(r)) * ok, c = r > 0 ? COL.w : COL.a, k = 0.35 + 1.15 * Math.abs(r); return [0, 1, 2].map((j) => H.lerp(COL.n[j] * 0.5, c[j] * k, s)); };
    let nd = 0;
    const layout = (t) => {
      /* tight threads pull NQ toward them */
      let W = 0; q.set(0, 0, 0); for (let i = 0; i < N; i++) { const k = Math.abs(cur[i]) ** 1.5; q.addScaledVector(dir[i], k); W += k; }
      core.set(q.x / Math.max(1, W) * 3.4, q.y / Math.max(1, W) * 3.4, 0.9); nq.position.copy(core);
      nd = 0; let dn = 0;
      for (let i = 0; i < N; i++) {
        const r = cur[i], s = Math.abs(r), loose = (1 - s) ** 1.6, d = dir[i], c = paint(r, have[i]);
        sag[i].set(-d.y * Math.sign(d.x) * d.y * 0.5, -(0.35 + Math.abs(d.x) * 0.9), 0.25).multiplyScalar(loose * 1.15);
        const am = pluck[i] * Math.exp(-(t - pluckT[i]) * 2.6);
        set('iA', i, [core.x, core.y, core.z]); set('iB', i, [anchor[i].x, anchor[i].y, anchor[i].z]); set('iV', i, [sag[i].x, sag[i].y, sag[i].z]);
        set('iC', i, [...c, 0.55 + 0.45 * s]); set('iW', i, [0.013 + 0.032 * s * s, am]);
        const n = have[i] ? s * PER : 0;
        for (let k = 0; k < PER; k++) { const grow = H.clamp(n - k, 0, 1); if (grow <= 0.02) break; const u = 0.13 + 0.8 * (k + 0.5) / PER; on(i, u, a); a.z += am * Math.sin(Math.PI * u) * Math.sin(t * 34 - u * 5); const z = 0.062 * dewR[nd] * grow * (0.7 + 0.5 * s); m4.makeScale(z, z * 1.08, z).setPosition(a); dew.setMatrixAt(nd, m4); dew.setColorAt(nd, col.setRGB(c[0] * 0.8 + 0.12, c[1] * 0.8 + 0.12, c[2] * 0.8 + 0.12)); nd++; }
        const z = 0.14 + 0.12 * s; bead.setMatrixAt(i, m4.makeScale(z, z, z).setPosition(anchor[i])); bead.setColorAt(i, col.setRGB(c[0] * 0.9 + 0.05, c[1] * 0.9 + 0.05, c[2] * 0.9 + 0.05));
      }
      for (let j = 0; j < RINGS.length; j++) for (let i = 0; i < N; i++) {
        const e = N + j * N + i, r = cur[12 + i], s = Math.abs(r), i2 = (i + 1) % N, c = paint(r, have[12 + i]), f = RINGS[j];
        on(i, f, a); on(i2, f, b); v.copy(core).sub(a).add(q.copy(core).sub(b)).multiplyScalar(0.5).normalize().multiplyScalar(a.distanceTo(b) * (0.05 + 0.2 * (1 - s))); v.y -= 0.16 * (1 - s) * f;
        set('iA', e, [a.x, a.y, a.z]); set('iB', e, [b.x, b.y, b.z]); set('iV', e, [v.x, v.y, v.z]); set('iC', e, [c[0] * 0.6, c[1] * 0.6, c[2] * 0.6, 0.34 + 0.4 * s]); set('iW', e, [0.009 + 0.011 * s, 0]);
        if (have[12 + i] && s > 0.5) for (let k = 0; k < 3; k++) { const u = (k + 1) / 4, z = 0.034 * dewR[nd] * H.smooth(0.5, 0.8, s); if (z < 0.004) break; q.copy(a).lerp(b, u).addScaledVector(v, 4 * u * (1 - u)); m4.makeScale(z, z, z).setPosition(q); dew.setMatrixAt(nd, m4); dew.setColorAt(nd, col.setRGB(c[0] * 0.5 + 0.1, c[1] * 0.5 + 0.1, c[2] * 0.5 + 0.1)); nd++; dn++; }
      }
      dew.count = nd; dew.instanceMatrix.needsUpdate = true; dew.instanceColor.needsUpdate = true; bead.instanceMatrix.needsUpdate = true; bead.instanceColor.needsUpdate = true;
      for (const n in at) at[n].needsUpdate = true;
    };

    let week = F.length - 1;
    const tags = w.markets.map((m, i) => { const l = dir[i].x < 0, side = Math.abs(dir[i].x) > 0.6, e = ctx.tag('<b></b> <i></i>', HEX.n, l !== side ? 'r' : ''); e.querySelector('b').textContent = m.s; return { el: e, i, p: anchor[i].clone().add(new THREE.Vector3(side ? dir[i].x * 0.35 : -dir[i].x * 0.9, side ? 0.62 : Math.sign(dir[i].y) * 0.62, 0)), hide: true }; });
    const core0 = { el: ctx.tag('<b>NQ</b>', '#EAF6FF', ''), p: new THREE.Vector3(), hide: true }; tags.push(core0);
    const label = () => { for (const g of tags) { if (g.i == null) continue; const r = F[week][1][g.i]; g.el.querySelector('i').textContent = r == null ? '' : String(Math.abs(r)); g.el.style.setProperty('--tag-c', HEX[kind(r, slack)]); g.el.classList.toggle('wm-slack', kind(r, slack) === 'n'); g.w = null; }
      const last = week === F.length - 1; put('big', w.pull[week] == null ? '—' : String(w.pull[week])); put('bigK', (last ? '' : H.md(F[week][0]).split(' ')[0] + ' ' + F[week][0].slice(0, 4) + ': ') + 'average tie of 100' + (last ? ', to ' + H.md(w.asof) : '')); };
    const picks = w.markets.map((m, i) => ({ i, p: anchor[i], kick: 'Tied to NQ', title: m.n, color: HEX[kind(m.r, slack)],
      rows: [['Now, of 100', short(m.r, slack)], ['3 months ago', m.was == null ? null : short(m.was, slack)], ['Since ' + m.since.slice(0, 4), range(m)], ['A normal rise', kind(m.r, slack) === 'n' ? 'no clear NQ move' : 'NQ ' + (m.nq_pts > 0 ? '+' : '−') + H.int(Math.abs(m.nq_pts)) + ' points'], ['Still tied 3 months later', m.hold == null ? null : m.hold + '% of days']],
      note: 'A normal rise is ' + m.typ + (m.unit === '%' ? '%' : ' basis points') + ' in a day. Tied means moved together, not caused.' + (m.hold == null ? '' : ' Still tied: ' + H.int(m.hold_n) + ' days checked.') }));
    goTo = (i) => { const p = anchor[i].clone().project(camera); return [(p.x * 0.5 + 0.5) * innerWidth, (-p.y * 0.5 + 0.5) * innerHeight]; };
    setWeek(week); for (let k = 0; k < 24; k++) cur[k] = 0;
    label();
    let now = 0, live = 0;
    ctx.scrub({ walk: true, label: 'Walk ' + Math.round(F.length / 52) + ' years', n: F.length, value: week, fmt: (i) => H.md(F[i][0]).split(' ')[0] + ' ' + F[i][0].slice(0, 4),
      on: (i) => { week = i; setWeek(i); label(); live = 1; if (ctx.still) { cur.set(want); layout(now); } ctx.redraw(); } });
    const ok = F.map((x, i) => i).filter((i) => w.pull[i] != null), best = (f) => ok.reduce((x, i) => (f(i) > f(x) ? i : x), ok[0]), y10 = w.markets.findIndex((m) => m.k === 'y10');
    jumps([['Loosest web', best((i) => -w.pull[i])], ['Tightest web', best((i) => w.pull[i])], ['Yields most against', best((i) => -(F[i][1][y10] || 0))], ['Now', F.length - 1]]);
    return {
      scene, camera, target: new THREE.Vector3(0, 0, 0), tags, picks, frame: { w: 5.9, h: 8.9 }, passes: [new Grade({ exposure: 1.15, vignette: 0.25 })],
      onPick: (it) => { if (it) { pluck[it.i] = 0.10 + 0.16 * (1 - Math.abs(cur[it.i])); pluckT[it.i] = now; live = 1; } },
      update(t, dt) {
        now = t; U.uT.value = t; U.uIn.value = dt ? H.ease(t / 1.8) : 1;
        let mv = 0; const k = dt ? 1 - Math.exp(-dt * 5) : 1;
        if (t > 0.5 || !dt) for (let i = 0; i < 24; i++) { const d = want[i] - cur[i]; if (Math.abs(d) > 0.0005) { cur[i] += d * k; mv = 1; } }
        for (let i = 0; i < N; i++) if (t - pluckT[i] < 2.4) mv = 1; else pluck[i] = 0;
        if (mv || live || t < 1) layout(t); live = 0;
        core0.p.copy(core); core0.p.y += 0.75; for (const g of tags) g.hide = dt && t < 1.5;
      },
      dispose() { env.dispose(); },
    };
  },
};
const low = (n) => (/^(S&P|VIX|Dow)/.test(n) ? n : n[0].toLowerCase() + n.slice(1));
const range = (m) => { const f = (x) => (Math.abs(x) + (x < 0 ? ' against' : ' with')); return m.lo < 0 && m.hi > 0 ? 'from ' + f(m.lo) + ' to ' + f(m.hi) : Math.min(Math.abs(m.lo), Math.abs(m.hi)) + ' to ' + Math.max(Math.abs(m.lo), Math.abs(m.hi)); };
boot(hub);
