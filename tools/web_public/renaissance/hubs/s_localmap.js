/* DATA HUB localmap (wave 12-26, d-local). The view IS the data: Maryland at night, one light for every business with a phone and no
 * working website listed, and a column of light over each square (about 0.8 mile) as tall as the doors in it. A chip leaves one trade
 * lit. Data: nq/hubs/localmap.json (counts per square, no names). A light stands at a random spot INSIDE its own square, not on its address. */
import { boot, json, put, H, THREE } from './hubs.js?v=10';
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
  id: 'localmap', still: 9, bloom: { strength: 0.42, radius: 0.45, threshold: 0.3 },
  orbit: { yaw: 0.34, pitch: 0.72, dist: 13, minPitch: 0.28, maxPitch: 1.45, minDist: 3.2, maxDist: 24, drift: 0.05 },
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
  build({ lite, still, tag }, D) {
    const scene = new THREE.Scene(); scene.fog = new THREE.FogExp2(0x000000, 0.028);
    const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 80), target = new THREE.Vector3(0, 0, 0.25), home = target.clone();
    const root = new THREE.Group(); scene.add(root);

    // the land: each county a dark plate standing out of black water, its outline a thin line
    const land = new THREE.MeshBasicMaterial({ color: 0x111C27 }), thin = new THREE.MeshBasicMaterial({ color: 0x080D13 }), side = new THREE.MeshBasicMaterial({ color: 0x2C4256 });
    const lp = [], lq = [];
    for (const o of D.outline) for (const r of o.rings) {
      const pts = r.map(([x, y]) => new THREE.Vector2(X(x), -Z(y)));
      const sh = new THREE.Shape(pts), g = new THREE.ExtrudeGeometry(sh, { depth: 0.09, bevelEnabled: false });
      g.rotateX(-Math.PI / 2); g.translate(0, -0.09, 0);
      root.add(new THREE.Mesh(g, [o.full ? land : thin, side]));
      const to = o.full ? lp : lq;
      for (let i = 0; i < pts.length - 1; i++) to.push(pts[i].x, 0.004, -pts[i].y, pts[i + 1].x, 0.004, -pts[i + 1].y);
    }
    for (const [a, c, op] of [[lp, 0x86A6C0, 0.62], [lq, 0x4F667A, 0.42]]) {
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(a, 3));
      root.add(new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: c, transparent: true, opacity: op })));
    }

    // one light per business, inside its own square
    const rnd = H.rng(1226), pos = [], kind = [], seed = [];
    for (const c of D.grid) {
      let down = c[3 + NT]; const lat = latOf(D, c), lon = lonOf(D, c), n = inCell(D, c, 'all');
      let left = n;
      for (let t = 0; t <= NT; t++) for (let q = 0; q < c[2 + t]; q++) {
        const isDown = rnd() < down / left; if (isDown) down--; left--;
        pos.push(X(lon + (rnd() - 0.5) * D.box[3]), 0.012, Z(lat + (rnd() - 0.5) * D.box[2])); kind.push(t + (isDown ? 20 : 0)); seed.push(rnd());
      }
    }
    const pg = new THREE.BufferGeometry();
    pg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); pg.setAttribute('aK', new THREE.Float32BufferAttribute(kind, 1)); pg.setAttribute('aS', new THREE.Float32BufferAttribute(seed, 1));
    const U = { uFrom: { value: -1 }, uTo: { value: -1 }, uMix: { value: 1 }, uPx: { value: 1 }, uRise: { value: still ? 1 : 0 }, uC: { value: new THREE.Color(ACC) }, uA: { value: 0.5 } };
    const glow = (l) => H.clamp(0.95 - total(D, l) / 40000, 0.42, 0.95);      // fewer lights on = each a little brighter
    const LIT = 'float lit(float w){ float d = step(19.5, aK), t = aK - 20.0 * d; return w < -0.5 ? 1.0 : w > 90.0 ? d : 1.0 - step(0.5, abs(t - w)); }';
    const pm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: U,
      vertexShader: 'attribute float aK, aS; uniform float uFrom, uTo, uMix, uPx, uRise; varying float vL; varying float vS;' + LIT
        + 'void main(){ vL = mix(lit(uFrom), lit(uTo), uMix) * smoothstep(aS * 0.6, aS * 0.6 + 0.4, uRise); vS = aS; vec4 m = modelViewMatrix * vec4(position, 1.0);'
        + 'gl_PointSize = clamp(uPx * (0.6 + aS * 0.7) * (0.55 + 0.75 * vL) / -m.z, 1.2, 60.0); gl_Position = projectionMatrix * m; }',
      fragmentShader: 'uniform vec3 uC; uniform float uA; varying float vL; varying float vS; void main(){ float d = length(gl_PointCoord - 0.5) * 2.0; float a = pow(max(0.0, 1.0 - d), 1.6);'
        + 'gl_FragColor = vec4(mix(vec3(0.16, 0.2, 0.26), mix(uC, vec3(1.0, 0.92, 0.88), vS * 0.3), vL), a * (0.10 + uA * vL)); }' });
    root.add(new THREE.Points(pg, pm));

    // a column of light over each square: its height is the number of doors there
    const N = D.grid.length, cg = new THREE.BoxGeometry(D.box[3] * KX * 0.52, 1, D.box[2] * KY * 0.52); cg.translate(0, 0.5, 0);
    const from = new Float32Array(N), to = new Float32Array(N), delay = new Float32Array(N);
    cg.setAttribute('aA', new THREE.InstancedBufferAttribute(from, 1)); cg.setAttribute('aB', new THREE.InstancedBufferAttribute(to, 1)); cg.setAttribute('aD', new THREE.InstancedBufferAttribute(delay, 1));
    const V = { uMix: { value: 0 }, uC: { value: new THREE.Color(ACC) } };
    const cm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: V,
      vertexShader: 'attribute float aA, aB, aD; uniform float uMix; varying float vY; varying float vH; varying float vN;'
        + 'void main(){ float k = clamp((uMix - aD * 0.55) / 0.45, 0.0, 1.0); k = 1.0 - pow(1.0 - k, 3.0); float h = mix(aA, aB, k); vH = h; vY = position.y; vec3 p = position; p.y *= max(h, 0.0001);'
        + 'vN = 0.62 + 0.38 * abs(normal.x) + 0.5 * step(0.5, normal.y); gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(p, 1.0); }',
      fragmentShader: 'uniform vec3 uC; varying float vY; varying float vH; varying float vN; void main(){ if (vH < 0.02) discard; float a = 0.10 + 0.62 * vY * smoothstep(0.02, 0.7, vH);'
        + 'gl_FragColor = vec4(mix(uC, vec3(1.0, 0.9, 0.86), smoothstep(0.9, 1.0, vY) * 0.6) * vN, a); }' });
    const cols = new THREE.InstancedMesh(cg, cm, N), M = new THREE.Matrix4(); cols.frustumCulled = false;
    D.grid.forEach((c, i) => { M.makeTranslation(X(lonOf(D, c)), 0.004, Z(latOf(D, c))); cols.setMatrixAt(i, M); delay[i] = c[1] / 140; });
    root.add(cols);
    let scale = 1; const height = (n) => n * scale;
    const setTo = (l) => { let m = 1; for (const c of D.grid) m = Math.max(m, inCell(D, c, l)); scale = 2.6 / m; D.grid.forEach((c, i) => { to[i] = height(inCell(D, c, l)); }); cg.attributes.aB.needsUpdate = true; };

    // the best areas carry a number and a name
    const tags = [0, 1, 2].map((i) => ({ el: tag('', '#FF8A78', i % 2 ? 'r' : ''), p: new THREE.Vector3() }));
    const label = () => tags.forEach((g, i) => {
      const a = S.areas[i]; g.hide = !a; if (!a) return;
      const s = g.el.firstChild; s.replaceChildren(el('b', '', a.town), document.createTextNode(' ' + int(a.n))); g.w = null;
      g.p.set(X(lonOf(D, a.c)), height(inCell(D, a.c, S.lens)) + 0.12, Z(latOf(D, a.c)));
    });
    const code = (l) => (l === 'all' ? -1 : l === 'down' ? 99 : D.trades.findIndex((t) => t.id === l));
    let k = 1, rise = still ? 1 : 0, dur = 1.8, flyT = null, now = 0;
    const entered = still || Q.get('intro') === '0' || (window.OlyOnce && window.OlyOnce.instant);
    setTo(S.lens); U.uFrom.value = U.uTo.value = code(S.lens); U.uA.value = glow(S.lens); label();
    if (entered) { from.set(to); V.uMix.value = 1; rise = 1; U.uRise.value = 1; } else { k = 0; }
    const picks = () => S.areas.concat(best(D, S.lens, 24).slice(5)).map((a) => {
      const all = a.mem.reduce((s, [x]) => s + inCell(D, x, 'all'), 0), dn = a.mem.reduce((s, [x]) => s + x[3 + NT], 0);
      const by = D.trades.map((t, i) => [t.name, a.mem.reduce((s, [x]) => s + x[2 + i], 0)]).sort((x, y) => y[1] - x[1]).slice(0, 3);
      return { p: new THREE.Vector3(X(lonOf(D, a.c)), height(inCell(D, a.c, S.lens)), Z(latOf(D, a.c))), kick: 'About 2.5 miles across', title: a.town + (a.zip ? ', ' + a.zip : ''), color: '#FF8A78', area: a,
        rows: [[S.lens === 'all' ? 'Open doors' : S.lens === 'down' ? 'Broken sites' : D.trades.find((t) => t.id === S.lens).name, int(a.n)], ...(S.lens === 'all' ? by.map(([n, v]) => [n, int(v)]) : [['All trades', int(all)]]), ...(S.lens === 'down' ? [] : [['Broken site', int(dn)]]), ['Calling ' + CALLS + ' a week', H.pts(a.n / CALLS, a.n < 10 * CALLS ? 1 : 0) + ' weeks of work']] };
    });
    let cache = null;
    S.scene = {
      lens(l) {
        // start from what is on screen now, so a fast second tap never jumps
        const m = V.uMix.value; for (let i = 0; i < N; i++) { const q = 1 - Math.pow(1 - H.clamp((m - delay[i] * 0.55) / 0.45, 0, 1), 3); from[i] += (to[i] - from[i]) * q; }
        cg.attributes.aA.needsUpdate = true; setTo(l); U.uFrom.value = U.uTo.value; U.uTo.value = code(l); U.uA.value = glow(l); k = 0; dur = 0.7; V.uMix.value = 0; U.uMix.value = 0; cache = null; label(); flyT = home.clone();
        if (still) { k = 1; V.uMix.value = U.uMix.value = 1; }
      },
      fly(a) { flyT = new THREE.Vector3(X(lonOf(D, a.c)), 0.2, Z(latOf(D, a.c))); },
    };
    const mode = matchMedia('(prefers-reduced-motion: reduce)').matches;
    return {
      scene, camera, target, tags, frame: { w: 4.5, h: 4.0 },
      picks: () => cache || (cache = picks()), onPick: (it) => { flyT = it ? it.p.clone().setY(0.2) : null; },
      resize(w, h, dpr) { U.uPx.value = h * dpr * (lite ? 0.044 : 0.048); },
      update(t, dt) {
        now = t;
        if (k < 1) { k = Math.min(1, k + (mode ? 1 : dt / dur)); V.uMix.value = k; U.uMix.value = Math.min(1, k * 1.4); }
        if (rise < 1) { rise = Math.min(1, rise + (mode ? 1 : dt / 1.6)); U.uRise.value = rise; }
        if (flyT) { target.lerp(flyT, dt ? 1 - Math.exp(-dt * 5) : 1); if (target.distanceTo(flyT) < 0.004) flyT = null; }
      },
    };
  },
};
boot(mod);
