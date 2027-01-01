/* Data hub "The chip wafer" (night-1226, lane d-chips). A silicon wafer that IS the data (nq/hubs/chips.json, tools/hubs/chips_build.py):
 * ten slices = ten chip companies, 24 rings = 24 quarters (newest outside), the height of a die = that quarter's sales, its colour = days of
 * unsold stock against that company's own six-year average (blue = lean, red = piled up). The glut of 2022-23 shows as a red ring.
 * The slider grows the wafer ring by ring. Company figures only, never an account. */
import { boot, maybe, put, H, THREE } from './hubs.js?v=13';
import { studio, Grade, backdrop } from './film.js?v=1';
import { filmed } from './filmkit.js?v=7';

const R0 = 1.5, DR = 0.205, TALL = 5.4, DOC = document;
const LEAN = new THREE.Color(0.02, 0.36, 1.0), EVEN = new THREE.Color(0.40, 0.43, 0.46), FULL = new THREE.Color(1.0, 0.07, 0.04);
const bn = (v) => (v == null ? '—' : v >= 10 ? H.int(v) : H.pts(v, 1)) + ' billion dollars', $b = (v) => '$' + (v >= 10 ? H.int(v) : H.pts(v, 1)) + 'B';
const pct = (a, b) => { const x = (a / b - 1) * 100; return (x >= 0 ? 'up ' : 'down ') + H.int(Math.abs(x)) + '%'; };
const qn = (q) => q.slice(5) + ' ' + q.slice(0, 4);
const avg = (a) => { const b = a.filter((v) => v != null); return b.reduce((s, v) => s + v, 0) / b.length; };
const day = (s) => H.md(s) + ' ' + s.slice(0, 4);

/* the biggest seller sits at the back, the next ones beside it, the small ones in front, so no tower hides another */
const seat = (f) => { const a = f.slice().sort((x, y) => y.sales.at(-1) - x.sales.at(-1)), n = a.length, o = new Array(n); a.forEach((x, i) => { o[(i % 2 ? (i + 1) / 2 : n - i / 2) % n] = x; }); return o; };

const hub = {
  id: 'chips', still: 9, clear: 0x000000,
  bloom: { strength: 0.35, radius: 0.55, threshold: 0.9 },
  orbit: { yaw: -1.885, pitch: 0.78, dist: 27, minPitch: 0.2, maxPitch: 1.45, drift: 0.1 },
  oneK: 'Now',
  one({ d }) {
    const a = d.last, b = d.year_ago, k = a.days - b.days;
    return 'Ten big chip companies sold ' + bn(a.sales) + ' in the latest quarter, ' + pct(a.sales, b.sales) + ' in a year. Unsold stock is ' +
      (Math.abs(k) < 5 ? 'steady' : k > 0 ? 'building' : 'shrinking') + ' at ' + H.int(a.days) + ' days.';
  },
  async data() {
    const d = await maybe('../../nq/hubs/chips.json');
    if (!d || !d.firms || !d.firms.length || (d.quarters || []).length < 8) throw new Error('no signal or no file yet. Open it again in a minute.');
    return { d };
  },
  text({ d }) {
    const a = d.last, b = d.year_ago, n = d.nq, f = (t) => t.up + ' of ' + t.n;
    put('big', $b(a.sales)); put('bigK', 'sales, ' + qn(a.q));
    put('days', H.int(a.days) + ' days'); put('daysK', 'Stock on hand (' + H.int(b.days) + ' a year ago)');
    put('peak', H.int(d.peak.days) + ' days'); put('peakK', 'Worst glut, ' + qn(d.peak.q));
    put('spend', $b(a.spend)); put('spendK', 'Spent on plants (' + $b(b.spend) + ' a year ago)');
    put('nq', 'Chip companies are a big part of the Nasdaq 100, so this is the background, not a trade signal. In the 3 months after the filings were in, NQ rose ' + f(n.stock_up) +
      ' times when stock was building and ' + f(n.stock_down) + ' when it was shrinking. Any 3 months since ' + n.from.slice(0, 4) + ': ' + H.int(n.base.up / n.base.n * 100) + ' in 100. Too few and too close to trade on.');
    put('src', 'Source: ' + d.source + ', read ' + day(d.asof) + '. Quarters are lined up by calendar. Filings since ' + qn(d.since) + '; NQ to ' + day(n.to) + '.' + (d.stale && d.stale.length ? ' Not refreshed last time: ' + d.stale.join(', ') + '.' : ''));
    const box = DOC.querySelector('[data-k="list"]'), m = Math.max(...d.firms.map((x) => x.sales.at(-1)));
    d.firms.slice().sort((x, y) => y.sales.at(-1) - x.sales.at(-1)).forEach((x) => {
      const r = DOC.createElement('div'); r.className = 'dc-r'; r.innerHTML = '<span></span><span></span><i></i>';
      r.children[0].textContent = x.name + ' '; const em = DOC.createElement('em'); em.textContent = H.int(x.days.at(-1)) + ' days of stock'; r.children[0].append(em);
      r.children[1].textContent = $b(x.sales.at(-1)); r.children[2].style.setProperty('--w', (x.sales.at(-1) / m * 100).toFixed(1) + '%'); box.append(r);
    });
  },
  build(ctx, { d }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(32, 1, 0.1, 400);
    backdrop(scene, 0x000000, 0x010204);
    scene.environment = studio(ctx.renderer, { keyK: 6, rim: 0xd6ecff, rimK: 9, fill: 0x4f8fc8, fillK: 1, room: 0x04070a });
    const sun = new THREE.DirectionalLight(0xffffff, 1.5); sun.position.set(-6, 9, 5); scene.add(sun);
    const Q = d.quarters, nq = Q.length, F = seat(d.firms), nf = F.length, RO = R0 + nq * DR, wedge = Math.PI * 2 / nf, gap = 0.07;
    const top = Math.max(...F.map((f) => Math.max(...f.sales))), hOf = (v) => 0.05 + v / top * TALL;
    const norm = F.map((f) => avg(f.days));
    const tone = (fi, q) => { const v = F[fi].days[q]; if (v == null) return EVEN.clone(); const k = H.clamp((v / norm[fi] - 1) / 0.35, -1, 1);
      return EVEN.clone().lerp(k < 0 ? LEAN : FULL, Math.pow(Math.abs(k), 0.7)); };
    const mid = (fi) => (fi + 0.5) * wedge, polar = (r, a, y) => new THREE.Vector3(Math.cos(a) * r, y, Math.sin(a) * r);

    /* the wafer: a polished disc, a thin bevel, the notch every real wafer has, and the soft colour shift of etched silicon */
    const disc = new THREE.Mesh(new THREE.CylinderGeometry(RO + 0.45, RO + 0.4, 0.14, ctx.lite ? 96 : 200), new THREE.MeshStandardMaterial({ color: 0x1b242c, roughness: 0.22, metalness: 0.95 }));
    disc.position.y = -0.08; scene.add(disc);
    disc.material.onBeforeCompile = (s) => {
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWp = (modelMatrix * vec4(position, 1.0)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp;')
        .replace('#include <emissivemap_fragment>', `vec3 vv = normalize(cameraPosition - vWp); vec2 rd = normalize(vWp.xz + 1e-4); float g = dot(rd, vv.xz) * 2.6 + length(vWp.xz) * 0.16;
          vec3 film = mix(vec3(0.01, 0.05, 0.12), vec3(0.02, 0.17, 0.19), 0.5 + 0.5 * cos(g * 3.0)); totalEmissiveRadiance += film * (0.25 + 0.75 * pow(clamp(1.0 - abs(vv.y), 0.0, 1.0), 1.5));`);
    };
    const notch = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.2, 24), new THREE.MeshBasicMaterial({ color: 0x000000 })); notch.position.copy(polar(RO + 0.45, 0, -0.08)); scene.add(notch);

    /* the dies: every company-quarter is cut into small square dies of the same height, so the slice reads as silicon */
    const cells = [];
    for (let fi = 0; fi < nf; fi++) for (let q = 0; q < nq; q++) {
      const r = R0 + (q + 0.5) * DR, a0 = fi * wedge + gap / 2 * (R0 + 1.5) / r, a1 = (fi + 1) * wedge - gap / 2 * (R0 + 1.5) / r, n = Math.max(2, Math.round((a1 - a0) * r / DR));
      for (let i = 0; i < n; i++) cells.push({ fi, q, r, a: a0 + (i + 0.5) / n * (a1 - a0), w: (a1 - a0) * r / n * 0.86 });
    }
    const geo = new THREE.BoxGeometry(1, 1, 1); geo.translate(0, 0.5, 0);
    const N = cells.length, aQ = new Float32Array(N), aF = new Float32Array(N); cells.forEach((c, i) => { aQ[i] = c.q; aF[i] = c.fi; });
    geo.setAttribute('aQ', new THREE.InstancedBufferAttribute(aQ, 1)); geo.setAttribute('aF', new THREE.InstancedBufferAttribute(aF, 1));
    const U = { uUp: { value: 0 }, uRing: { value: nq - 1 }, uSel: { value: -1 }, uN: { value: nq } };
    const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.3, metalness: 0.35 });
    mat.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, U);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float aQ; attribute float aF; uniform float uUp; uniform float uRing; uniform float uN; varying float vTop; varying float vQ; varying float vF; varying float vH; varying float vG;')
        .replace('#include <begin_vertex>', `vec3 transformed = vec3(position); float grow = smoothstep(0.0, 1.0, clamp(uUp * 1.6 - aQ / uN * 0.6, 0.0, 1.0)) * clamp(uRing - aQ + 1.0, 0.0, 1.0);
          vH = position.y; transformed.y *= max(grow, 0.004); vTop = normal.y; vQ = aQ; vF = aF; vG = clamp(uRing - aQ + 1.0, 0.0, 1.0);`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vTop; varying float vQ; varying float vF; varying float vH; varying float vG; uniform float uRing; uniform float uSel;')
        .replace('#include <color_fragment>', '#include <color_fragment>\nvec3 tone = diffuseColor.rgb; diffuseColor.rgb = tone * mix(0.22, 0.5, step(0.5, vTop)) * mix(0.35, 1.0, clamp(vH, 0.0, 1.0));')
        .replace('#include <emissivemap_fragment>', `float dim = (uSel < -0.5 || abs(uSel - vF) < 0.5) ? 1.0 : 0.16; dim *= mix(0.07, 1.0, vG); float rim = (1.0 - smoothstep(0.0, 1.4, abs(uRing - vQ)));
          diffuseColor.rgb *= dim; totalEmissiveRadiance += tone * dim * (step(0.5, vTop) * (0.22 + 0.4 * rim) + (1.0 - step(0.5, vTop)) * pow(clamp(vH, 0.0, 1.0), 5.0) * 0.12);`);
    };
    const dies = new THREE.InstancedMesh(geo, mat, N), o = new THREE.Object3D();
    cells.forEach((c, i) => { o.position.copy(polar(c.r, c.a, 0)); o.rotation.set(0, -c.a, 0); o.scale.set(DR * 0.84, hOf(F[c.fi].sales[c.q]), c.w); o.updateMatrix(); dies.setMatrixAt(i, o.matrix); dies.setColorAt(i, tone(c.fi, c.q)); });
    dies.frustumCulled = false; scene.add(dies);

    let ring = nq - 1, sel = -1;
    const at = (fi) => polar(R0 + (ring + 0.5) * DR, mid(fi), hOf(F[fi].sales[ring]) + 0.12);
    const big = F.map((f, i) => [f.sales.at(-1), i]).sort((a, b) => b[0] - a[0]).slice(0, 3).map((x) => x[1]);
    const tags = F.map((f, fi) => ({ el: ctx.tag('<b></b>', '#BFE4FF', ''), p: at(fi), key: big.includes(fi), fi }));
    tags.forEach((g) => { g.el.querySelector('b').textContent = F[g.fi].name; });
    const detail = (fi) => { const f = F[fi], y = ring >= 4 ? f.sales[ring - 4] : null, v = f.days[ring];
      return { fi, at: () => at(fi), kick: qn(Q[ring]) + ' · ' + f.kind, title: f.name, color: '#7FD0FF',
        rows: [['Sales', bn(f.sales[ring])], ['In a year', y ? pct(f.sales[ring], y) : '—'], ['Unsold stock', v == null ? '—' : H.int(v) + ' days'], ['Its usual', H.int(norm[fi]) + ' days'], ['On plants', bn(f.spend[ring])]],
        note: v == null ? '' : v > norm[fi] * 1.08 ? 'More unsold stock than it usually holds.' : v < norm[fi] * 0.92 ? 'Less unsold stock than it usually holds.' : 'About its usual amount of stock.' }; };
    const sc = ctx.scrub({ walk: true, label: 'Quarter', n: nq, value: nq - 1, fmt: (k) => qn(Q[k]) + ' · ' + H.int(d.total[k].days) + ' days',
      on: (k) => { ring = k; for (const g of tags) g.p.copy(at(g.fi)); if (ctx.redraw) ctx.redraw(); } });
    return filmed({
      scene, camera, target: new THREE.Vector3(0, innerWidth < 900 ? 1.3 : 1.5, 0), tags, passes: [new Grade({ exposure: 1.1 })], frame: { w: RO + 0.9, h: innerWidth < 900 ? 6.4 : 7 },
      picks: () => F.map((f, fi) => detail(fi)),
      onPick: (it) => { sel = it ? it.fi : -1; },
      update(t, dt) {
        const e = dt ? 1 - Math.exp(-dt * 10) : 1;
        U.uUp.value = H.ease((t - 0.2) / 2.2); U.uRing.value += (ring - U.uRing.value) * e; U.uSel.value = sel;
        for (const g of tags) g.hide = t < 2;
      },
    }, { redraw: ctx.redraw });
  },
};
boot(hub);
