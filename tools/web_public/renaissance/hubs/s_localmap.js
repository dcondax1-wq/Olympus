/* DATA HUB localmap (wave 12-26, d-local; picture rebuilt night-1228, looks-a). A fibre-optic lamp: Maryland cut from black granite, one glass fibre for every
 * business with a phone and no working website listed, as tall as the number of doors in its square (about 0.8 mile). A chip leaves one trade lit.
 * Data: nq/hubs/localmap.json (counts per square, no names). A fibre stands at a random spot INSIDE its own square, not on its address. */
import { boot, json, put, H, THREE } from './hubs.js?v=10';
import { studio, Grade, backdrop } from './film.js?v=1';
import { sun, hook, poster, NOISE3 } from './look_kit.js?v=2';
import { inCell, total, best, say, int, latOf, lonOf, NT } from './localcore.js?v=1';

const $ = (id) => document.getElementById(id), Q = new URLSearchParams(location.search);
const ACC = 0xFF8A78, KX = 7.4, KY = KX / Math.cos(39.2 * Math.PI / 180), LAT0 = 39.2, LON0 = -76.86;
const X = (lon) => (lon - LON0) * KX, Z = (lat) => -(lat - LAT0) * KY;
const CALLS = (() => { try { const c = JSON.parse(localStorage.getItem('agency.closemath.v1') || 'null'); return c && c.calls >= 10 && c.calls <= 500 ? Math.round(c.calls) : 100; } catch (e) { return 100; } })();      // his own pace from Close math, else 100
const S = { lens: 'all', D: null, scene: null };
const el = (t, c, s) => { const e = document.createElement(t); if (c) e.className = c; if (s != null) e.textContent = s; return e; };

const LENS = (D) => [['all', 'All trades'], ...[...D.trades].sort((a, b) => b.per100 - a.per100).map((t) => [t.id, t.name]), ['down', 'Broken site']];

function bars(box, rows, base, on) {
  const max = Math.max(base, ...rows.map((r) => r.per100));
  box.replaceChildren(...rows.map((r) => {
    const d = el('div', 'lc-bar' + (r.id && r.id === on ? ' is-on' : '')), u = el('u');
    u.style.setProperty('--v', (r.per100 / max).toFixed(3)); u.style.setProperty('--b', (base / max).toFixed(3));
    d.append(el('span', '', r.name.replace(" County", '').replace("Prince George's", 'Pr. George\'s')), u, el('em', '', r.per100.toFixed(0))); return d;
  }));
}

function show(D) {
  const L = S.lens, areas = S.areas = best(D, L, 5), t = D.trades.find((x) => x.id === L);
  put('big', int(total(D, L))); put('bigK', L === 'down' ? 'broken sites' : t ? t.name.toLowerCase() + ', no working site' : 'with no working site');
  $('lcOne').textContent = say(D, L);
  for (const b of $('lcChips').children) { const on = b.dataset.l === L; b.setAttribute('aria-pressed', String(on)); if (on) { const r = b.parentNode; r.scrollLeft = b.offsetLeft - r.offsetLeft - (r.clientWidth - b.offsetWidth) / 2; } }
  $('lcAreas').replaceChildren(...areas.map((a, i) => {
    const li = el('li'), b = el('button', 'lc-place'); b.type = 'button';
    b.append(el('i', '', String(i + 1)), el('span', '', a.town + (a.zip ? ', ' + a.zip : '')), el('span', '', int(a.n) + (L === 'down' ? ' sites' : ' doors')));
    b.addEventListener('click', () => { const m = document.querySelector('.hub-more[aria-expanded="true"]'); if (m && m.offsetParent) m.click(); if (S.scene) S.scene.fly(a); }); li.append(b); return li;
  }));
  const pl = t || [...D.trades].sort((a, b) => b.per100 - a.per100)[0], spot = L === 'down' ? areas[0] : best(D, pl.id, 1)[0], wk = spot.n / CALLS;
  put('plan', (L === 'down' ? 'Broken sites' : pl.name) + ' around ' + spot.town + ' ' + spot.zip + ': ' + int(spot.n) + ' to call. At ' + CALLS + ' calls a week that is ' + (wk < 1.05 ? 'one week or less' : 'about ' + (wk < 3 ? Math.round(wk * 10) / 10 : Math.round(wk)) + ' weeks')
    + '. One trade in one area means one demo site and one script fit every call.');
  bars($('lcTrades'), [...D.trades].sort((a, b) => b.per100 - a.per100), D.base.per100, L);
}

function pick(l) { const x = document.querySelector('.hub-detail:not([hidden]) .hub-detail-x'); if (x) x.click(); S.lens = l; show(S.D); if (S.scene) S.scene.lens(l); }

const mod = {
  id: 'localmap', still: 9, clear: 0x010203, bloom: { strength: 0.4, radius: 0.5, threshold: 0.75 },
  orbit: { yaw: 0.34, pitch: 0.5, dist: 13, minPitch: 0.16, maxPitch: 1.45, minDist: 3.2, maxDist: 24, drift: 0.05 },
  async data() { try { const D = await json('../../nq/hubs/localmap.json'); if (!D.grid.length) throw new Error('empty'); return D; }
    catch (e) { document.body.classList.add('lc-none'); put('big', ''); put('bigK', ''); $('lcOne').textContent = 'The map has not reached this phone yet. Open it once with a signal and try again.'; window.HUB.ready = true; throw new Error('no signal'); } },
  text(D) {
    S.D = D;
    const want = Q.get('trade'); if (LENS(D).some(([id]) => id === want)) S.lens = want;
    $('lcChips').replaceChildren(...LENS(D).map(([id, name]) => { const b = el('button', 'lc-chip', name); b.type = 'button'; b.dataset.l = id; b.addEventListener('click', () => pick(id)); return b; }));
    bars($('lcCounties'), D.counties, D.base.per100);
    const c = D.check;
    put('cant', 'A map without a website is not proof that there is none. ' + (c.looked
      ? 'We looked again: ' + int(c.looked) + ' names were tried as their own .com address and ' + int(c.found) + ' turned out to have a site, so they are gone from the map. That test finds only about ' + c.hit100 + ' of 100 real sites, so we estimate ' + c.still100 + ' of 100 lights still have one. '
      : '') + 'Search the name before you call. The map also cannot tell who would buy.');
    put('src', D.source + '. The count of all businesses includes one-person businesses, which maps often miss. Each phone number counts once; toll-free and chain numbers are out.');
    show(D);
  },
  build({ lite, still, tag, renderer }, D) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(32, 1, 0.1, 160), target = new THREE.Vector3(-0.15, 0.55 + poster(-0.8), 0.3), home = target.clone(), root = new THREE.Group(); scene.add(root);
    backdrop(scene, 0x05080c, 0x000000); scene.environment = studio(renderer, { keyK: 6, rim: 0xcfe2ff, rimK: 11, fill: 0x5f7a94, fillK: 1, room: 0x04060a });
    const key = sun(renderer, scene, { from: [-11, 9, -8], size: 9, k: 1.1, map: lite ? 1024 : 2048, soft: 3, nb: 0.02, bias: -0.0005 });

    /* the light the fibres throw on the stone: doors per square, blurred, read by the granite. Two channels: before and after a chip */
    const GX = 192, GZ = 176, bx = [X(D.box[1] - 0.12), X(D.box[1] + 126 * D.box[3])], bz = [Z(D.box[0] + 108 * D.box[2]), Z(D.box[0] - 0.05)], pool = new Float32Array(GX * GZ * 4), ptex = new THREE.DataTexture(pool, GX, GZ, THREE.RGBAFormat, THREE.FloatType); ptex.minFilter = ptex.magFilter = THREE.LinearFilter;
    const splat = (l) => { let m = 1e-6; for (let i = 0; i < GX * GZ; i++) { pool[4 * i] = pool[4 * i + 1]; pool[4 * i + 1] = 0; }
      for (const c of D.grid) { const n = inCell(D, c, l); if (!n) continue; const u = (X(lonOf(D, c)) - bx[0]) / (bx[1] - bx[0]) * GX, v = (Z(latOf(D, c)) - bz[0]) / (bz[1] - bz[0]) * GZ; for (let y = Math.max(0, Math.floor(v - 5)); y < Math.min(GZ, v + 5); y++) for (let x = Math.max(0, Math.floor(u - 5)); x < Math.min(GX, u + 5); x++) { const d = (x + 0.5 - u) ** 2 + (y + 0.5 - v) ** 2, i = 4 * (y * GX + x) + 1; pool[i] += n * Math.exp(-d / 5); } }
      for (let i = 1; i < pool.length; i += 4) m = Math.max(m, pool[i]); for (let i = 1; i < pool.length; i += 4) pool[i] = Math.sqrt(pool[i] / m); ptex.needsUpdate = true; };
    const U = { uFrom: { value: -1 }, uTo: { value: -1 }, uMix: { value: 1 }, uPx: { value: 1 }, uRise: { value: still ? 1 : 0 }, uT: { value: 0 }, uC: { value: new THREE.Color(0xff4432) }, uA: { value: 0.5 }, uH: { value: 1 }, uPool: { value: ptex }, uB: { value: new THREE.Vector4(bx[0], bz[0], 1 / (bx[1] - bx[0]), 1 / (bz[1] - bz[0])) } };

    /* the stone: each county a polished slab of black granite; the ones we call in stand higher */
    const granite = (full) => hook(new THREE.MeshStandardMaterial({ color: full ? 0x0a0e13 : 0x05070a, roughness: full ? 0.3 : 0.5, metalness: 0.15 }), { u: U, vHead: 'varying vec3 vQ; varying float vTop;', vMain: 'vQ = position; vTop = step(.5, normal.y);', fHead: 'varying vec3 vQ; varying float vTop; uniform sampler2D uPool; uniform vec4 uB; uniform float uMix; uniform float uRise; uniform vec3 uC;' + NOISE3,
      fColor: 'float gr = k3(vQ * 95.), gs = k3(vQ * 210.); diffuseColor.rgb *= .55 + .7 * gr + 1.6 * smoothstep(.8, .95, gs);', fRough: 'roughnessFactor *= .8 + .5 * gr;',
      fGlow: 'vec2 pl = texture2D(uPool, (vQ.xz - uB.xy) * uB.zw).rg; float gl = mix(pl.x, pl.y, uMix) * uRise; totalEmissiveRadiance += uC * uC * gl * gl * (.5 + .4 * gr) * vTop;' });
    const mats = [granite(true), granite(false)], lp = [], lq = [];
    for (const o of D.outline) for (const q of o.rings) {
      const pts = q.map(([x, y]) => new THREE.Vector2(X(x), -Z(y))), dp = o.full ? 0.3 : 0.12, g = new THREE.ExtrudeGeometry(new THREE.Shape(pts), { depth: dp, bevelEnabled: false }); g.rotateX(-Math.PI / 2); g.translate(0, o.full ? -dp : -0.3, 0);
      const m = new THREE.Mesh(g, mats[o.full ? 0 : 1]); m.castShadow = m.receiveShadow = true; root.add(m);
      const to = o.full ? lp : lq, y = o.full ? 0.004 : -0.176; for (let i = 0; i < pts.length - 1; i++) to.push(pts[i].x, y, -pts[i].y, pts[i + 1].x, y, -pts[i + 1].y);
    }
    for (const [a, c, op] of [[lp, 0x9fc0dc, 0.6], [lq, 0x4F667A, 0.35]]) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(a, 3)); root.add(new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: c, transparent: true, opacity: op }))); }
    const sea = new THREE.Mesh(new THREE.CircleGeometry(40, 48).rotateX(-Math.PI / 2), hook(new THREE.MeshStandardMaterial({ color: 0x010204, roughness: 1, metalness: 0, envMapIntensity: .05 }), { vHead: 'varying vec2 vF;', vMain: 'vF = position.xz;', fHead: 'varying vec2 vF;', fColor: 'diffuseColor.rgb *= 1. - smoothstep(6., 22., length(vF));' })); sea.position.y = -0.31; sea.receiveShadow = true; root.add(sea);

    /* the fibres: one per business, inside its own square; the bundle opens a little toward the top */
    const N = D.grid.length, cellA = new Float32Array(N), cellB = new Float32Array(N), delay = new Float32Array(N), rnd = H.rng(1226), at = [], fan = [], inf = [], cell = [];
    D.grid.forEach((c, ci) => { let down = c[3 + NT], left = inCell(D, c, 'all'); const lat = latOf(D, c), lon = lonOf(D, c); delay[ci] = c[1] / 140;
      for (let t = 0; t <= NT; t++) for (let q = 0; q < c[2 + t]; q++) { const isDown = rnd() < down / left; if (isDown) down--; left--; const ox = rnd() - 0.5, oz = rnd() - 0.5, sd = rnd(), a = rnd() * 6.2832;
        at.push(X(lon + ox * D.box[3]), Z(lat + oz * D.box[2])); fan.push(ox * 0.17 + Math.cos(a) * 0.045, -oz * 0.17 + Math.sin(a) * 0.045); inf.push(t + (isDown ? 20 : 0), sd, delay[ci], Math.max(0, 1 - 1.5 * (ox * ox + oz * oz))); cell.push(ci); } });
    const F = cell.length, SEG = lite ? 3 : 5, aH = new THREE.InstancedBufferAttribute(new Float32Array(F * 2), 2), aP = new THREE.InstancedBufferAttribute(new Float32Array(at), 2), aF = new THREE.InstancedBufferAttribute(new Float32Array(fan), 2), aI = new THREE.InstancedBufferAttribute(new Float32Array(inf), 4); aH.setUsage(THREE.DynamicDrawUsage);
    const HEAD = `attribute vec2 aP; attribute vec2 aF; attribute vec4 aI; attribute vec2 aH; uniform float uFrom, uTo, uMix, uPx, uRise, uT; varying float vL; varying float vS; varying float vY;
      float lit(float w){ float d = step(19.5, aI.x), t = aI.x - 20. * d; return w < -.5 ? 1. : w > 90. ? d : 1. - step(.5, abs(t - w)); }
      vec3 fibre(float y, out float h){ float k = clamp((uMix - aI.z * .4) / .6, 0., 1.); k = 1. - pow(1. - k, 3.); vL = mix(lit(uFrom), lit(uTo), k); vS = aI.y; float r = 1. - pow(1. - clamp((uRise - aI.z * .35) / .65, 0., 1.), 3.);
        h = (.035 + mix(aH.x * lit(uFrom), aH.y * lit(uTo), k) * (.62 + .30 * aI.w + .08 * aI.y)) * r; float b = y * y * min(1., h * 1.3); vec2 sw = vec2(sin(uT * .8 + aP.x * 1.7 + aI.y * 1.5), cos(uT * .63 + aP.y * 1.9)) * .012 * h; vY = y; return vec3(aP.x + (aF.x + sw.x) * b, .002 + y * h, aP.y + (aF.y + sw.y) * b); }`;
    const fg = new THREE.InstancedBufferGeometry(), fp = [], fi = []; for (let i = 0; i <= SEG; i++) fp.push(-0.5, i / SEG, 0, 0.5, i / SEG, 0); for (let i = 0; i < SEG; i++) fi.push(2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 1, 2 * i + 3, 2 * i + 2);
    fg.setAttribute('position', new THREE.Float32BufferAttribute(fp, 3)); fg.setIndex(fi); for (const [n, a2] of [['aP', aP], ['aF', aF], ['aI', aI], ['aH', aH]]) fg.setAttribute(n, a2); fg.instanceCount = F;
    const fibres = new THREE.Mesh(fg, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: U,
      vertexShader: HEAD + 'varying float vX; void main(){ float h; vec3 p = fibre(position.y, h); vec4 m = modelViewMatrix * vec4(p, 1.); float w = max(.0085, -m.z * uPx); m.x += position.x * w * (h < .002 ? 0. : 1.); vX = position.x * 2.; gl_Position = projectionMatrix * m; }',
      fragmentShader: 'uniform vec3 uC; uniform float uT; varying float vL; varying float vS; varying float vY; varying float vX; void main(){ float e = 1. - vX * vX * .6; float run = smoothstep(.93, 1., 1. - abs(fract(vY * .8 - uT * .16 + vS * 5.) - .5)); vec3 c = mix(vec3(.010, .014, .02), uC * uC * (.03 + .22 * vY * vY * vY + .35 * run * vY), vL) * e; gl_FragColor = vec4(c, 1.); }' })); fibres.frustumCulled = false; root.add(fibres);
    const tg = new THREE.InstancedBufferGeometry(); tg.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); tg.setIndex([0, 1, 2, 0, 2, 3]); for (const [n, a2] of [['aP', aP], ['aF', aF], ['aI', aI], ['aH', aH]]) tg.setAttribute(n, a2); tg.instanceCount = F;
    const tips = new THREE.Mesh(tg, new THREE.ShaderMaterial({ uniforms: U, vertexShader: HEAD + 'varying vec2 vC; void main(){ float h; vec3 p = fibre(1., h); vec4 m = modelViewMatrix * vec4(p, 1.); float w = max(.0105, -m.z * uPx * 1.05) * mix(.55, 1. + .35 * aI.y, vL) * step(.004, h); m.xy += position.xy * w; m.z += .004; vC = position.xy; gl_Position = projectionMatrix * m; }',
      fragmentShader: 'uniform vec3 uC; uniform float uA; varying float vL; varying float vS; varying vec2 vC; void main(){ float d = dot(vC, vC); if (d > 1.) discard; vec3 c = mix(uC * uC, vec3(1., .72, .62), .06 + .6 * step(.9, vS)); gl_FragColor = vec4(mix(vec3(.03, .04, .055), c * (.6 + uA * .9) * (1.1 - .5 * d), vL), 1.); }' })); tips.frustumCulled = false; root.add(tips);
    const glow = (l) => H.clamp(0.95 - total(D, l) / 40000, 0.42, 0.95);      // fewer lights on = each a little brighter
    let scale = 1; const height = (n) => n * scale;
    const setTo = (l) => { let m = 1; for (const c of D.grid) m = Math.max(m, inCell(D, c, l)); scale = 2.6 / m; D.grid.forEach((c, i) => { cellB[i] = height(inCell(D, c, l)); }); const a = aH.array; for (let i = 0; i < F; i++) { a[2 * i] = cellA[cell[i]]; a[2 * i + 1] = cellB[cell[i]]; } aH.needsUpdate = true; splat(l); };
    void key;

    // the best areas carry a number and a name
    const tags = [0, 1, 2].map((i) => ({ el: tag('', '#FF8A78', i % 2 ? 'r' : ''), p: new THREE.Vector3() }));
    const label = () => tags.forEach((g, i) => {
      const a = S.areas[i]; g.hide = !a; if (!a) return;
      const s = g.el.firstChild; s.replaceChildren(el('b', '', a.town), document.createTextNode(' ' + int(a.n))); g.w = null;
      g.p.set(X(lonOf(D, a.c)), height(inCell(D, a.c, S.lens)) + 0.12, Z(latOf(D, a.c)));
    });
    const code = (l) => (l === 'all' ? -1 : l === 'down' ? 99 : D.trades.findIndex((t) => t.id === l));
    let k = 1, rise = still ? 1 : 0, dur = 0.7, flyT = null, now = 0;
    const entered = still || Q.get('intro') === '0' || (window.OlyOnce && window.OlyOnce.instant);
    setTo(S.lens); cellA.set(cellB); setTo(S.lens); U.uFrom.value = U.uTo.value = code(S.lens); U.uA.value = glow(S.lens); label();
    if (entered) { rise = 1; U.uRise.value = 1; }
    const picks = () => S.areas.concat(best(D, S.lens, 24).slice(5)).map((a) => {
      const all = a.mem.reduce((s, [x]) => s + inCell(D, x, 'all'), 0), dn = a.mem.reduce((s, [x]) => s + x[3 + NT], 0);
      const by = D.trades.map((t, i) => [t.name, a.mem.reduce((s, [x]) => s + x[2 + i], 0)]).sort((x, y) => y[1] - x[1]).slice(0, 3);
      return { p: new THREE.Vector3(X(lonOf(D, a.c)), height(inCell(D, a.c, S.lens)), Z(latOf(D, a.c))), kick: 'About 2.5 miles across', title: a.town + (a.zip ? ', ' + a.zip : ''), color: '#FF8A78', area: a,
        rows: [[S.lens === 'all' ? 'Open doors' : S.lens === 'down' ? 'Broken sites' : D.trades.find((t) => t.id === S.lens).name, int(a.n)], ...(S.lens === 'all' ? by.map(([n, v]) => [n, int(v)]) : [['All trades', int(all)]]), ...(S.lens === 'down' ? [] : [['Broken site', int(dn)]]), ['Calling ' + CALLS + ' a week', H.pts(a.n / CALLS, a.n < 10 * CALLS ? 1 : 0) + ' weeks of work']], note: S.lens === 'down' ? int(a.n) + ' businesses here list a site that does not open.' : int(a.n) + ' businesses here list a phone but no working website.' };
    });
    let cache = null;
    S.scene = {
      lens(l) {
        const m = U.uMix.value; if (m > 0.5) cellA.set(cellB);      // a fast second tap starts from the picture that is nearly there
        const was = m > 0.5 ? U.uTo.value : U.uFrom.value; setTo(l); U.uFrom.value = was; U.uTo.value = code(l); U.uA.value = glow(l); k = 0; U.uMix.value = 0; cache = null; label(); flyT = home.clone();
        if (still) { k = 1; U.uMix.value = 1; }
      },
      fly(a) { flyT = new THREE.Vector3(X(lonOf(D, a.c)), 0.2, Z(latOf(D, a.c))); },
    };
    const mode = matchMedia('(prefers-reduced-motion: reduce)').matches;
    return {
      scene, camera, target, tags, frame: { w: innerWidth < 900 ? 3.35 : 4.6, h: 3.1 }, passes: [new Grade({ exposure: 1.2 })],
      picks: () => cache || (cache = picks()), onPick: (it) => { flyT = it ? it.p.clone().setY(0.2) : null; },
      resize(w, h, dpr) { U.uPx.value = 2 * Math.tan(camera.fov * Math.PI / 360) / h * Math.max(0.55, 1.15 / dpr); },      // a fibre is never thinner than this many screen px
      update(t, dt) {
        now = t; if (!mode && !still) U.uT.value = t;
        if (k < 1) { k = Math.min(1, k + (mode ? 1 : dt / dur)); U.uMix.value = k; }
        if (rise < 1) { rise = Math.min(1, rise + (mode ? 1 : dt / 1.1)); U.uRise.value = rise; }
        if (flyT) { target.lerp(flyT, dt ? 1 - Math.exp(-dt * 5) : 1); if (target.distanceTo(flyT) < 0.004) flyT = null; }
      },
    };
  },
};
boot(mod);
