/* Economy (wave 12-26, d-macro). The economy as one machine: a steel shaft with eight cams. The outline of a cam IS five years of one number
 * (one month = one step around it, far from the shaft = high), and a rod rides on it, so turning the shaft plays the months. Groups: jobs,
 * prices, growth, the Fed. Data: nq/hubs/economy.json (BLS, BEA, Federal Reserve; tools/hubs/economy_build.py). Nothing here is typed in. */
import { boot, json, maybe, put, H, THREE } from './hubs.js?v=13';
import { studio, Grade, backdrop, mirror } from './film.js?v=1';

const DOC = document, SVGNS = ['http', '://www.w3.org/2000/svg'].join('');
const COL = { jobs: 0x5fc8ff, prices: 0xff7a68, growth: 0x5ff0b8, fed: 0xf2f6fa }, CSS = { jobs: '#8AD6FF', prices: '#FF9A8F', growth: '#86F2CB', fed: '#E3EAF0' };
const FULL = { jobs: 'Jobs added a month (3-month average)', unemp: 'Unemployment rate', cpi: 'Prices against a year earlier', core: 'Prices without food and energy, on a year', spend: 'What people buy after inflation, on a year', fact: 'Industrial output, on a year', gdp: 'Whole economy, yearly pace of the quarter', rate: 'Middle of the Fed’s target range' };
const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const mName = (m) => H.MON[+m.slice(5) - 1] + ' ' + m.slice(0, 4), mShort = (m) => H.MON[+m.slice(5) - 1];
const val = (c, v) => (v == null ? '—' : c.unit === 'k' ? (v < 0 ? '−' : '+') + Math.abs(v) + 'k' : (v < 0 ? '−' : '') + Math.abs(v).toFixed(c.id === 'rate' ? 2 : 1) + '%');
const rate = (v) => (v - 0.125).toFixed(2) + ' to ' + (v + 0.125).toFixed(2) + '%';
const table = (head, rows) => { const t = el('table', 'mc-t'), h = el('tr'); head.forEach((x) => h.append(el('th', '', x))); t.append(h);
  for (const r of rows) { const tr = el('tr'); r.forEach((x) => { const td = el('td'); if (x && x.nodeType) td.append(x); else if (Array.isArray(x)) { if (x[3]) { const k = el('span', 'mc-k'), n = el('span', 'mc-nm'); k.style.setProperty('--k', x[3]); n.append(k, DOC.createTextNode(x[0])); td.append(n); } else td.append(DOC.createTextNode(x[0])); if (x[1]) td.append(el('small', '', x[1])); if (x[2]) td.className = x[2]; } else td.textContent = x; tr.append(td); }); t.append(tr); } return t; };
function spark(c) {
  const s = DOC.createElementNS(SVGNS, 'svg'), W = 84, Hh = 24, a = c.v.map((v, i) => [i, v]).filter((q) => q[1] != null), lo = Math.min(...a.map((q) => clip(c, q[1]))), hi = Math.max(...a.map((q) => clip(c, q[1])));
  const x = (i) => i / (c.v.length - 1) * (W - 4), y = (v) => 3 + (hi - clip(c, v)) / (hi - lo || 1) * (Hh - 6), add = (t, at) => { const e = DOC.createElementNS(SVGNS, t); for (const k in at) e.setAttribute(k, at[k]); s.append(e); };
  s.setAttribute('viewBox', '0 0 ' + W + ' ' + Hh); s.setAttribute('class', 'mc-sp'); s.setAttribute('aria-hidden', 'true');
  add('path', { d: a.map((q, k) => (k ? 'L' : 'M') + x(q[0]).toFixed(1) + ' ' + y(q[1]).toFixed(1)).join('') }); const z = a[a.length - 1]; add('circle', { cx: x(z[0]), cy: y(z[1]), r: 2.5 }); return s;
}
/* the reopening year 2021 is off the scale of everything after it: drawn values stop at the range since 2022 */
const lim = (c) => (c._l = c._l || (() => { const a = c.v.slice(12).filter((v) => v != null); return [Math.min(...a), Math.max(...a)]; })());
const clip = (c, v) => H.clamp(v, lim(c)[0], lim(c)[1]);

const hub = {
  id: 'economy', still: 12, clear: 0x000000,
  bloom: { strength: 0.24, radius: 0.5, threshold: 0.95 },
  orbit: { yaw: 0.28, pitch: 0.42, dist: 26, minPitch: 0.08, maxPitch: 1.2, drift: 0.06 },
  oneK: 'Now',
  one: ({ r }) => r.headline,
  async data() { const r = await json('../../nq/hubs/economy.json').catch(() => { throw new Error('the economy figures did not load. Check the signal and open this page again.'); }); const R = await maybe('../../nq/hubs/release.json'); return { r, R, C: r.cams }; },
  text({ r, R, C }) {
    const by = Object.fromEntries(C.map((c) => [c.id, c])), M = r.months, i = by.cpi, s = r.study;
    put('span', 'to ' + mName(r.asof)); put('big', i.now.toFixed(1) + '%'); put('bigK', 'inflation, ' + mShort(M[i.at]) + ' on a year');
    put('cap', 'One shaft, eight cams. The outline of a cam is one number since January 2021, a month at a time: far from the shaft means high. The rod rides on it and points at the month you pick. Press play and the shaft turns through the years.');
    const t = table(['', 'Now', '3 mo. ago', 'Since 2021'], C.map((c) => [[c.name, c.id === 'gdp' ? 'quarter to ' + mShort(M[c.at]) : c.id === 'rate' ? 'since ' + H.md(c.set) : mShort(M[c.at]), '', CSS[c.g]], c.id === 'rate' ? c.now.toFixed(2) + '%' : val(c, c.now), val(c, c.was), spark(c)]));
    DOC.getElementById('ecTab').append(t);
    put('tabN', 'Jobs is the average of 3 months; the latest single month was ' + (r.last_jobs >= 0 ? '+' : '−') + Math.abs(r.last_jobs) + 'k. Inflation, core, spending and output are against a year earlier. The Fed rate is the middle of ' + rate(by.rate.now) + '. The small lines stop at the range since 2022, because the 2021 reopening is far off the scale. October 2025 prices and unemployment were never published (government shutdown), so October 2026 has no 12-month inflation either.');
    /* the next reports; what the crowd expects comes from the Release days file when that is there */
    const LN = { cpi: ['Inflation', '8:30 AM'], jobs: ['Jobs report', '8:30 AM'], fed: ['Fed decision', '2:00 PM'] }, day = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
    const nx = r.next.filter((q) => q[0] >= day), sg = (v, d) => (v < 0 ? '−' : '+') + Math.abs(v).toFixed(d);
    const exp = ([d, k]) => { const q = (R && R.crowd_next || {})[k]; return !q || q.day !== d ? '—' : k === 'jobs' ? [sg(q.exp, 0) + 'k', 'last ' + (r.last_jobs < 0 ? '−' : '+') + Math.abs(r.last_jobs) + 'k'] : [sg(q.exp, 2) + '%', 'on the month']; };
    if (nx.length) DOC.getElementById('ecNext').append(table(['', 'Crowd expects', 'Time ET'], nx.map((q) => [[LN[q[1]][0], H.md(q[0])], exp(q), LN[q[1]][1]])));
    put('nextN', nx.length ? 'Crowd = what Kalshi’s prices add up to, when there is a market open. Release days shows what NQ does with a surprise.' : 'No dates on file yet.');
    const row = (nm, q, a, b) => [[nm, q.a.n + ' + ' + q.b.n + ' reports'], [q.a.up + '%', (q.a.avg >= 0 ? '+' : '−') + Math.abs(q.a.avg).toFixed(1) + '%'], [q.b.up + '%', (q.b.avg >= 0 ? '+' : '−') + Math.abs(q.b.avg).toFixed(1) + '%'], q.p.toFixed(2)];
    DOC.getElementById('ecNq').append(table(['NQ up a month later', 'Good', 'Bad', 'Luck'], [row('Inflation lower / higher', s.cpi), row('Job growth faster / slower', s.jobs), row('Jobless rate lower / higher', s.unemp)]));
    const pm = Math.min(s.cpi.p, s.jobs.p, s.unemp.p);
    put('means', pm > 0.05 ? 'Nothing here to trade on. Whether a report made the economy look better or worse, NQ rose over the next 20 sessions about as often as always (' + s.cpi.base.up + '% of all stretches). By the time a number is out, it is in the price. Use this page to know the backdrop, and Release days for the minutes that matter.' : 'One split stands out from luck, but three were looked at. Treat it as a hint.');
    put('nqN', 'A month = 20 sessions. Reports since ' + mName(s.from.slice(0, 7)) + '. The small number is the average NQ move. Any 20-session stretch: up ' + s.cpi.base.up + '%, average +' + s.cpi.base.avg.toFixed(1) + '%. Luck = how often shuffled labels split as wide; under 0.05 would be worth a look. The three questions were written down before the answers were seen.');
    put('cannot', 'Where NQ goes. Price moves on the surprise, not the level: Release days has what the crowd expected each time. Jobs, spending, output and growth are revised for years: these are today’s figures, not what the screen said that morning.');
    put('src', 'Source: ' + r.src + '. Updated ' + H.md(r.built) + '.');
  },
  build(ctx, { r, C }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(28, 1, 0.1, 400), phone = innerWidth < 900, M = r.months, N = M.length, STEP = Math.PI * 2 / (N + 5);
    backdrop(scene, 0x0a1119, 0x010203);
    scene.environment = studio(ctx.renderer, { keyK: 12, rim: 0xcfe6ff, rimK: 11, fill: 0x7fb0d8, fillK: 2.6, room: 0x0a1118 });
    const sun = new THREE.DirectionalLight(0xf2f8ff, 1.1); sun.position.set(-5, 9, 7); scene.add(sun);
    const rig = new THREE.Group(), shaft = new THREE.Group(); scene.add(rig); rig.add(shaft);
    /* the cams, top to bottom, a wider gap between the groups */
    let y = 0; const Y = C.map((c, i) => { if (i) y -= C[i - 1].g === c.g ? 0.92 : 1.22; return y; }), base = -y + 0.95; Y.forEach((v, i) => { Y[i] = v + base; });
    const TOP = Y[0] + 0.75, R0 = 0.6, AMP = 1.0, SUB = ctx.lite ? 3 : 6, TK = 0.2;
    const filled = C.map((c) => { const [lo, hi] = lim(c), k = c.v.map((v) => (v == null ? null : (clip(c, v) - lo) / (hi - lo || 1))); let a = null; for (let i = 0; i < N; i++) { if (k[i] == null) { let j = i; while (j < N && k[j] == null) j++; const b = j < N ? k[j] : a; for (let q = i; q < j; q++) k[q] = a + (b - a) * (q - i + 1) / (j - i + 1); } a = k[i]; } return k; });
    const h01 = (ci, m) => { const a = filled[ci], L = N + 5; m = ((m % L) + L) % L; const at = (i) => { i = ((i % L) + L) % L; if (i < N) return a[i]; const q = (i - N + 1) / 6; return a[N - 1] + (a[0] - a[N - 1]) * q; }, i = Math.floor(m), f = m - i, s = f * f * (3 - 2 * f); return at(i) + (at(i + 1) - at(i)) * s; };
    const rad = (ci, m) => R0 + AMP * h01(ci, m);
    const uNow = { value: 0 }, mats = [];
    const camGeo = (ci) => {
      const n = (N + 5) * SUB, P = [], Nn = [], Mm = [], I = [], hB = TK / 2, bv = 0.035;
      const ring = (dr, yy, nr, ny) => { const b = P.length / 3; for (let i = 0; i <= n; i++) { const m = i / SUB, a = m * STEP, q = rad(ci, m), e = (rad(ci, m + 0.2) - rad(ci, m - 0.2)) / (0.4 * STEP) / q, l = Math.hypot(1, e), cx = Math.cos(a), sz = Math.sin(a);
        P.push(cx * (q + dr), yy, -sz * (q + dr)); const ux = (cx + sz * e) / l, uz = (-sz + cx * e) / l; Nn.push(ux * nr, ny, uz * nr); Mm.push(m); } return b; };
      const strip = (a, b) => { for (let i = 0; i < n; i++) I.push(a + i, b + i, a + i + 1, a + i + 1, b + i, b + i + 1); };
      const s7 = 0.7071, a1 = ring(0, hB - bv, 1, 0), a2 = ring(0, -hB + bv, 1, 0); strip(a1, a2);
      const b1 = ring(-bv, hB, s7, s7), b2 = ring(0, hB - bv, s7, s7); strip(b1, b2); const c1 = ring(0, -hB + bv, s7, -s7), c2 = ring(-bv, -hB, s7, -s7); strip(c1, c2);
      const inner = (yy, ny) => { const b = P.length / 3; for (let i = 0; i <= n; i++) { const m = i / SUB, a = m * STEP; P.push(Math.cos(a) * 0.24, yy, -Math.sin(a) * 0.24); Nn.push(0, ny, 0); Mm.push(m); } return b; };
      const t0 = inner(hB, 1), t1 = ring(-bv, hB, 0, 1); strip(t0, t1); const d1 = ring(-bv, -hB, 0, -1), d0 = inner(-hB, -1); strip(d1, d0);
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(Nn, 3)); g.setAttribute('aM', new THREE.Float32BufferAttribute(Mm, 1)); g.setIndex(I); return g;
    };
    /* machined steel; fine turning marks, a line at every January, and the months around the rod light up in the group's colour */
    const camMat = (g) => { const m = new THREE.MeshStandardMaterial({ color: new THREE.Color(0xaebbc6), metalness: 0.92, roughness: 0.3, side: THREE.DoubleSide }), c = { value: new THREE.Color(COL[g]) };
      m.onBeforeCompile = (s) => { s.uniforms.uNow = uNow; s.uniforms.uC = c;
        s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float aM; varying float vM; varying vec3 vO;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvM = aM; vO = position;');
        s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vM; varying vec3 vO; uniform float uNow; uniform vec3 uC;')
          .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor += .07 * sin(length(vO.xz) * 120.) * step(' + (TK / 2 - 0.002).toFixed(3) + ', vO.y);')
          .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\nfloat rr = length(vO.xz); float L = ' + (N + 5).toFixed(1) + '; float d = abs(mod(vM - uNow + L * .5, L) - L * .5); float yr = abs(mod(vM + 6., 12.) - 6.); float ln = 1. - smoothstep(.03, .03 + fwidth(vM) * 1.5, yr); ln *= step(vM, ' + (N - 0.5).toFixed(1) + '); diffuseColor.rgb *= 1. - .7 * ln; float past = smoothstep(L - 3., 0., mod(uNow - vM + L, L)); diffuseColor.rgb *= mix(vec3(.55), vec3(1.) , .35 + .65 * past); float hot = exp(-d * d * .055); totalEmissiveRadiance += uC * (hot * .42 * smoothstep(.2, 1.6, rr) + exp(-d * d * 3.) * .5);'); };
      m.customProgramCacheKey = () => 'cam' + g; mats.push(m); return m; };
    const cams = C.map((c, i) => { const k = new THREE.Mesh(camGeo(i), camMat(c.g)); k.position.y = Y[i]; shaft.add(k); return k; });
    const steel = new THREE.MeshStandardMaterial({ color: 0xc8d2da, metalness: 1, roughness: 0.18 }), dark = new THREE.MeshStandardMaterial({ color: 0x2a343d, metalness: 0.9, roughness: 0.4 });
    const cyl = (r0, h, m, seg = 40) => new THREE.Mesh(new THREE.CylinderGeometry(r0, r0, h, seg), m);
    const rod0 = cyl(0.2, TOP + 0.1, steel); rod0.position.y = TOP / 2; shaft.add(rod0);
    const cap = cyl(0.3, 0.16, steel); cap.position.y = TOP + 0.02; shaft.add(cap); Y.forEach((v) => { const c = cyl(0.33, 0.34, dark); c.position.y = v; shaft.add(c); });
    const foot = cyl(0.95, 0.16, dark, 64); foot.position.y = 0.08; rig.add(foot); const lip = cyl(0.7, 0.24, steel, 64); lip.position.y = 0.13; rig.add(lip);
    /* the guide the rods slide in, and one rod per cam: roller, rod, lit end */
    const GX = 1.95, OUT = 1.42, post = new THREE.Mesh(new THREE.BoxGeometry(0.16, TOP, 0.3), dark); post.position.set(GX, TOP / 2, 0); rig.add(post);
    const fol = C.map((c, i) => { const g = new THREE.Group(); g.position.y = Y[i]; const w = cyl(0.12, 0.13, steel, 28), a = cyl(0.045, OUT, steel, 16); a.rotation.z = Math.PI / 2; a.position.x = 0.12 + OUT / 2; const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.115, 28, 18), new THREE.MeshBasicMaterial({ color: new THREE.Color(COL[c.g]).multiplyScalar(1.5) })); lamp.position.x = 0.12 + OUT; const nut = cyl(0.1, 0.36, dark, 6); nut.rotation.z = Math.PI / 2; nut.position.x = GX; nut.position.y = Y[i]; rig.add(nut); g.add(w, a, lamp); rig.add(g); g.lamp = lamp; return g; });
    const mir = mirror(scene, rig, { y: 0, keep: 0.86, fade: 7, r: 40, color: 0x04070a });
    const tags = C.map((c, i) => { const e = ctx.tag('<span class="mc-tag"><b></b><i></i></span>', CSS[c.g], ''); e.querySelector('i').textContent = c.name; return { el: e, b: e.querySelector('b'), key: true, hide: true, p: new THREE.Vector3(), i }; });
    /* the opening plays the years once; the slider and its play button do it by hand afterwards */
    let want = N - 1, cur = 0, byHand = false, shown = -1, sel = -1;
    const seen = (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches || !!(window.OlyOnce && !OlyOnce.first('hub-economy')); } catch (x) { return false; } })();
    if (ctx.still || seen) cur = N - 1;
    const label = (m) => { if (m === shown) return; shown = m; tags.forEach((g) => { const c = C[g.i], v = c.v[m], late = m === N - 1; g.b.textContent = late && c.id === 'rate' ? c.now.toFixed(2) + '%' : v == null ? (late ? val(c, c.now) : 'no figure') : val(c, v); g.w = null; }); };
    const bar = ctx.scrub({ label: 'Month', walk: true, n: N, value: N - 1, fmt: (i) => mName(M[i]), on: (i) => { want = i; byHand = true; if (ctx.still) { cur = want; if (ctx.redraw) ctx.redraw(); } } });
    const one = DOC.querySelector('.hub-card > .hub-one'), sl = DOC.querySelector('.hub-card > .hub-scrub'); if (one && sl) one.after(sl);
    const picks = () => C.map((c, i) => { const m = Math.round(cur), v = c.v[m]; return { i, at: () => fol[i].lamp.getWorldPosition(new THREE.Vector3()), kick: mName(M[m]), title: c.name, color: CSS[c.g],
      rows: [[mName(M[m]), v == null ? 'not published' : val(c, v)], ['A year before', m >= 12 && c.v[m - 12] != null ? val(c, c.v[m - 12]) : 'not on file'], ['Lowest since 2021', val(c, c.lo)], ['Highest since 2021', val(c, c.hi)]], note: FULL[c.id] + '.' }; });
    const e01 = (k) => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);
    return {
      scene, camera, target: new THREE.Vector3(phone ? 1.72 : 1.3, TOP * 0.5, 0), tags, picks, passes: [new Grade({ exposure: 1.35, vignette: 0.3 })], frame: { w: phone ? 3.4 : 3.6, h: TOP * 0.5 + 0.55 },
      onPick: (it) => { sel = it ? it.i : -1; },
      update(t, dt) {
        if (!byHand && !ctx.still && !seen) cur = (N - 1) * e01(H.clamp((t - 0.5) / 5.2, 0, 1)); else cur += (want - cur) * (dt ? 1 - Math.exp(-dt * 9) : 1);
        if (Math.abs(want - cur) < 0.01) cur = want;
        if (bar && !byHand && !ctx.still) bar.value(cur);                     // the slider and its month run along with the opening
        shaft.rotation.y = -cur * STEP; uNow.value = cur;
        fol.forEach((g, i) => { const x = rad(i, cur) + 0.12; g.position.x = x; g.lamp.scale.setScalar(sel === i ? 1.5 : 1); tags[i].p.set(x + 0.12 + OUT + 0.14, Y[i], 0); });
        label(Math.round(cur)); for (const g of tags) g.hide = t < 0.4; mir.sync();
      },
    };
  },
};
boot(hub);
