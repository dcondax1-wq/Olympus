/* Hub `headlines` · Headlines (wave 12-26, lane d-news). nq/hubs/headlines.json, built nightly by tools/hubs/headlines_build.py.
 * A music box (rebuilt night-1228, looks-a): every official release since late 2021 is one steel pin on the drum. The pin's height = how far NQ
 * travelled in the first 5 minutes against a normal 5 minutes at that clock time; its colour = where NQ stood after them (green higher, pink
 * lower). One track and one comb tooth per kind, the loudest on the left; the newest release sits at the comb, older ones go up and over the
 * top. The slider turns the drum through the years.
 * Official data and NQ futures bars only, never an account; no money figure. */
import { boot, json, put, H, THREE } from './hubs.js?v=10';
import { studio, Grade, backdrop } from './film.js?v=1';
import { turn, sun, hook, poster, RoundedBox } from './look_kit.js?v=2';

const DOC = document, K = 0.155, UP = '#5FE8B8', DN = '#FF7F9A';
const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const sgn = (x, d = 2) => (x > 0 ? '+' : x < 0 ? '−' : '') + H.pts(Math.abs(x), d);
const dayN = (d) => Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)) / 864e5;
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], wd = (d) => WD[new Date(dayN(d) * 864e5).getUTCDay()];
const clock = (t) => { const h = +t.slice(0, 2), m = t.slice(3); return (h % 12 || 12) + (m === '00' ? '' : ':' + m) + (h < 12 ? ' AM' : ' PM'); };
const etNow = () => { const o = {}; for (const p of new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(new Date())) o[p.type] = p.value; return o.year + '-' + o.month + '-' + o.day + 'T' + o.hour + ':' + o.minute; };
const times = (x) => (x >= 10 ? Math.round(x) : x.toFixed(1)) + 'x';
const loudWord = (x) => (x >= 4 ? 'very loud' : x >= 2 ? 'loud' : x >= 1.35 ? 'a little loud' : 'quiet');
const pts = (k) => k.now;          // the middle of the last 8 releases of its kind, high to low in points
let pickKind = () => {};

const hub = {
  id: 'headlines', still: 7, clear: 0x000101,
  bloom: { strength: 0.3, radius: 0.55, threshold: 0.8 },
  orbit: { yaw: 0.42, pitch: 0.42, dist: 40, minPitch: -0.1, maxPitch: 1.3, drift: 0.06 },
  oneK: 'Next',
  one({ j, by, next }) {
    const a = next[0], big = next.find((x) => by[x.k] && by[x.k].loud >= 4), k = a && by[a.k];
    if (!a || !k) return j.headline;
    const size = (q) => 'about ' + q.now + ' points';
    return k.name + ', ' + wd(a.d) + ' ' + H.md(a.d) + ' at ' + clock(a.t) + ': ' + size(k) + ' high to low in 5 minutes.' + (big && big !== a ? ' Then the loud one: ' + by[big.k].name + ', ' + wd(big.d) + ' ' + H.md(big.d) + ', ' + size(by[big.k]) + '.' : '');
  },
  async data() {
    const j = await json('../../nq/hubs/headlines.json').catch(() => { DOC.body.classList.add('nv-nodata'); throw new Error('no signal. Open this page again when you are online.'); }), by = {}, now = etNow(); j.kinds.forEach((k, i) => { by[k.id] = k; k.i = i; });
    return { j, by, next: j.next.filter((x) => x.d + 'T' + x.t > now) };
  },
  text({ j, by, next }) {
    const top = j.kinds[0], stat = (k) => { put('s1', pts(k) + ' points'); put('s2', times(k.hi) + ' normal'); put('s3', times(k.after) + ' normal'); }, all = () => { put('big', times(top.loud)); put('bigK', 'normal, on ' + top.name + ' day'); stat(top); };
    all(); put('src', j.source); put('method', j.method); put('asof', H.md(j.data_day) + ', ' + j.data_day.slice(0, 4)); put('where', 'Releases to ' + H.md(j.data_day));
    const about = (k) => {
      const v = j.events.filter((e) => e.k === k.id), up = v.filter((e) => e.p5 > 0).length, a = next.find((x) => x.k === k.id);
      return k.what + '. ' + (a ? 'Next: ' + wd(a.d) + ' ' + H.md(a.d) + ' at ' + clock(a.t) + '. ' : '') + 'The last ' + k.near_n + ' went ' + k.near[0] + ' to ' + k.near[1] + ' points high to low in 5 minutes, the middle ' + pts(k) + '. ' + 'NQ was higher after 5 minutes ' + up + ' of ' + v.length + ' times.';
    };
    const chips = DOC.getElementById('hlChips');
    const chip = (id, name) => { const b = el('button', 'hl-chip', name); b.type = 'button'; b.setAttribute('aria-pressed', id ? 'false' : 'true'); b.addEventListener('click', () => choose(id)); b.dataset.id = id; chips.append(b); };
    chip('', 'All'); j.kinds.forEach((k) => chip(k.id, k.name));
    const choose = (id) => {
      chips.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.id === id)));
      const k = by[id]; if (k) { put('big', times(k.loud)); put('bigK', 'normal, ' + k.n + ' releases'); stat(k); } else all();
      const one = DOC.querySelector('.hub-one'); if (one && one.lastChild) one.lastChild.textContent = k ? about(k) : hub.one({ j, by, next });
      pickKind(id);
    };
    hub.choose = choose;
    const nx = DOC.getElementById('hlNext');
    for (const x of next.slice(0, 7)) {
      const k = by[x.k], li = el('li'); if (!k) continue;
      li.append(el('time', '', wd(x.d) + ' ' + H.md(x.d) + ', ' + clock(x.t)), el('b', '', k.name), el('span', k.loud >= 4 ? 'is-loud' : '', loudWord(k.loud) + ', about ' + k.now + ' points'), el('small', '', k.what)); nx.append(li);
    }
    if (!nx.children.length) nx.append(el('li', '', 'Nothing on the official calendars in the next days.'));
    const la = DOC.getElementById('hlLanded');
    for (const x of j.landed.filter((q) => !/enforcement action|invites comment/i.test(q.h)).slice(0, 7)) {
      const li = el('li'), a = el('a', '', x.h); if (/^https:\/\/([\w-]+\.)*(bea|census|federalreserve)\.gov\//.test(x.url)) { a.href = x.url; a.rel = 'noopener'; a.target = '_blank'; }
      li.append(el('time', '', x.src + ' · ' + H.md(x.t) + ', ' + clock(x.t.slice(11, 16))), a); if (x.x && x.x.slice(0, 40) !== x.h.slice(0, 40)) li.append(el('p', '', x.x)); la.append(li);
    }
    const rk = DOC.getElementById('hlRank'), mx = top.loud;
    for (const k of j.kinds) {
      const li = el('li'), i = el('i'); i.style.setProperty('--x', String(k.loud / mx)); i.style.setProperty('--one', String(1 / mx));
      li.append(el('b', '', k.name), el('span', '', pts(k) + ' points' + (k.n < 20 ? ', only ' + k.n : '')), el('em', '', times(k.loud)), i); rk.append(li);
    }
    const c = by.cpi, m = j.base, g = j.kinds.reduce((a, k) => [a[0] + k.go, a[1] + k.go_n], [0, 0]);
    if (c) put('mean', 'A stop that is normal on a quiet morning is tiny on CPI morning: the last ' + c.near_n + ' went about ' + pts(c) + ' points from high to low in 5 minutes, and one in ten is ' + times(c.hi) + ' a normal one. The next hour is usually ' + times(c.after) + ' as wide too.');
    const q = j.loud_check; if (q && q.n) put('est', 'How good is "about N points"? Checked on ' + q.n + ' loud releases using only the ones before each: the real move was between half and double the estimate ' + Math.round(q.ok / q.n * 100) + '% of the time, and more than double it ' + Math.round(q.over / q.n * 100) + '%. Guessing a normal quiet day would fit ' + Math.round(q.plain / q.n * 100) + '%.');
    put('go', 'Does the first move keep going? On all releases the next 55 minutes went the same way ' + g[0] + ' of ' + g[1] + ' times (' + Math.round(g[0] / g[1] * 100) + '%). A coin gives 50%. The size is known in advance, the direction is not.');
    put('base', 'For comparison: ' + H.int(m.n) + ' quiet minutes with nothing on this list were twice as wide as normal ' + Math.round(m.x2 / m.n * 100) + '% of the time.');
  },
  build(ctx, { j, by }) {
    const { lite, still, tag, scrub } = ctx, ev = j.events, scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, 0.5, 300), phone = innerWidth < 900;
    const t0 = dayN(ev[0].d), t1 = dayN(ev[ev.length - 1].d), nk = j.kinds.length, R = 5.2, LW = 13.4 / nk, X = (i) => (i - (nk - 1) / 2) * LW, TURN = Math.PI * 2 * 0.94, COMB = 1.86;      // COMB: the angle of the comb, from the top toward you
    let calm = false; try { calm = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ }
    const first = !still && !calm && (!window.OlyOnce || window.OlyOnce.first('headlines.land'));
    backdrop(scene, 0x05090d, 0x000000); scene.environment = studio(ctx.renderer, { keyK: 7, rim: 0xcfe6ff, rimK: 10, fill: 0x6f93b4, fillK: 1.3, room: 0x05080c });
    const key = sun(ctx.renderer, scene, { from: [-13, 20, 16], size: 13, k: 1.35, map: lite ? 1024 : 2048, soft: 3, nb: 0.03, bias: -0.0005 });
    const steel = (c, rough, o = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: rough, metalness: 1, ...o }), G = new THREE.Group(), box3 = new THREE.Group(); scene.add(box3); box3.add(G);
    const mesh = (g, m, into = box3) => { const x = new THREE.Mesh(g, m); x.castShadow = x.receiveShadow = true; into.add(x); return x; };
    const tm = ev.map((e) => (dayN(e.d) - t0) / (t1 - t0)), hgt = ev.map((e) => 0.1 + K * e.loud), aOf = (q) => COMB - (1 - q) * TURN;                                     // where a release sits when the drum stands at the newest day
    const U = { uNow: { value: 1 }, uKind: { value: -1 }, uDim: { value: 0 }, uUp: { value: new THREE.Color(0x00c873) }, uDn: { value: new THREE.Color(0xff1f4a) } };

    /* the drum: brushed steel, one track per kind, a cut line for every new year, a tick for every month */
    const dg = new THREE.CylinderGeometry(R, R, 13.4 + 0.5, lite ? 96 : 180, 1, true); dg.rotateZ(-Math.PI / 2);
    const yearsA = []; for (let y = +ev[0].d.slice(0, 4) + 1; y <= +ev[ev.length - 1].d.slice(0, 4); y++) yearsA.push([y, aOf((dayN(y + '-01-01') - t0) / (t1 - t0))]);
    const drumM = hook(steel(0x3a434c, .44, { envMapIntensity: .62 }), { u: U, vHead: 'varying vec3 vQ;', vMain: 'vQ = position;', fHead: `varying vec3 vQ; uniform float uKind; uniform float uDim; float dh(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }`,
      fColor: `float ang = atan(vQ.z, vQ.y); float ln = vQ.x / ${LW.toFixed(4)} + ${(nk / 2).toFixed(1)}; float lf = abs(fract(ln) - .5); float brush = dh(vec2(floor(vQ.x * 90.), floor(ang * 14.))) * .5 + dh(vec2(floor(vQ.x * 40.), floor(ang * 5.))) * .5;
        float yr = 0.; ${yearsA.map(([, a]) => `{ float d = abs(atan(sin(ang - (${a.toFixed(4)})), cos(ang - (${a.toFixed(4)})))) * ${R.toFixed(1)}; yr = max(yr, smoothstep(.055, .03, d)); }`).join(' ')}
        float gro = smoothstep(.455, .485, lf); float on = 1. - uDim * step(.5, abs(floor(ln) - uKind)) * .55; diffuseColor.rgb *= (.62 + .5 * brush) * mix(1., .22, gro) * mix(1., .15, yr) * on;`,
      fRough: 'roughnessFactor = mix(roughnessFactor * (.8 + .5 * brush), .8, max(gro, yr));' });
    mesh(dg, drumM, G);
    /* its two ends: a turned rim, spokes you can see through on the near side, a toothed wheel */
    const toX = (g) => { g.rotateZ(-Math.PI / 2); return g; }, E0 = 13.4 / 2 + 0.25;
    for (const s of [-1, 1]) {
      const rim = toX(turn([[R - 0.75, -0.16], [R + 0.16, -0.16], [R + 0.22, -0.08], [R + 0.22, 0.1], [R + 0.16, 0.18], [R - 0.75, 0.18]], lite ? 80 : 140)); mesh(rim, steel(0xaebac6, .24), G).position.x = s * E0;
      const sp = new THREE.InstancedMesh(new RoundedBox(0.18, R - 1.5, 0.62, 0.07, 2), steel(0x7c8894, .3), 6), o = new THREE.Object3D(); for (let i = 0; i < 6; i++) { const a = i / 6 * 6.2832; o.position.set(s * E0, Math.cos(a) * (R / 2 + 0.1), Math.sin(a) * (R / 2 + 0.1)); o.rotation.set(a, 0, 0); o.updateMatrix(); sp.setMatrixAt(i, o.matrix); } sp.castShadow = true; G.add(sp);
      mesh(toX(turn([[0, -0.4], [0.85, -0.4], [1, -0.3], [1, 0.3], [0.85, 0.4], [0, 0.4]], 48, 0, Math.PI * 2, { open: true })), steel(0xc6d1db, .22), G).position.x = s * E0;
    }
    mesh(toX(turn([[0, -9.2], [0.42, -9.2], [0.5, -9.1], [0.5, 9.1], [0.42, 9.2], [0, 9.2]], 28, 0, Math.PI * 2, { open: true })), steel(0xd3dde6, .2), G);
    { const n = 56, s = new THREE.Shape(); for (let i = 0; i < n; i++) for (const [f, r] of [[0, 3.05], [.22, 3.05], [.34, 3.4], [.62, 3.4], [.74, 3.05]]) { const a = (i + f) / n * 6.2832; (i || f ? s.lineTo(Math.cos(a) * r, Math.sin(a) * r) : s.moveTo(r, 0)); } const h = new THREE.Path(); h.absarc(0, 0, 2.2, 0, 6.2832, true); s.holes.push(h);
      const g = new THREE.ExtrudeGeometry(s, { depth: 0.34, bevelEnabled: false, curveSegments: 40 }); g.rotateY(Math.PI / 2); mesh(g, steel(0x8c98a4, .28), G).position.x = E0 + 0.55; }

    /* the pins: one for every release. Height = how loud; the head carries the colour of where NQ stood after five minutes */
    const N = ev.length, pinG = turn([[0, 1], [.62, 1], [.9, .985], [1, .955], [1, 0]], lite ? 7 : 10, 0, Math.PI * 2, { open: true }), aE = new Float32Array(N * 4), pins = new THREE.InstancedMesh(pinG, null, N), o3 = new THREE.Object3D();
    ev.forEach((e, i) => { const a = aOf(tm[i]), x = X(by[e.k].i), th = e.k === 'claims' ? 0.05 : 0.085 + 0.05 * H.clamp(e.loud / 12, 0, 1); o3.position.set(x, Math.cos(a) * (R - 0.02), Math.sin(a) * (R - 0.02)); o3.rotation.set(a, 0, 0); o3.scale.set(th, hgt[i], th); o3.updateMatrix(); pins.setMatrixAt(i, o3.matrix); aE.set([tm[i], e.p5 > 0 ? 1 : e.p5 < 0 ? -1 : 0, by[e.k].i, e.loud], i * 4); });
    pinG.setAttribute('aE', new THREE.InstancedBufferAttribute(aE, 4));
    const pv = 'attribute vec4 aE; uniform float uNow; varying vec4 vE; varying float vY;', pm = 'float bornP = clamp((uNow - aE.x) / .012 + .5, 0., 1.); transformed.y *= max(bornP, .001); transformed.xz *= step(.02, bornP); vE = aE; vY = position.y * instanceMatrix[1][1] ; vY = position.y;';
    pins.material = hook(steel(0xb6c2ce, .26), { u: U, vHead: pv, vMain: pm, fHead: 'varying vec4 vE; varying float vY; uniform vec3 uUp; uniform vec3 uDn; uniform float uKind; uniform float uDim;',
      fColor: 'vec3 tn = vE.y > .5 ? uUp : vE.y < -.5 ? uDn : vec3(.5,.56,.62); float on = 1. - uDim * step(.5, abs(vE.z - uKind)) * .9, big = clamp(vE.w / 9., 0., 1.); float cap = smoothstep(1. - .62 * big - .18, 1., vY); diffuseColor.rgb = mix(diffuseColor.rgb, tn,   .35 + .6 * cap) * (.25 + .75 * on);',
      fGlow: 'totalEmissiveRadiance += tn * tn * (cap * cap * (.35 + 1.5 * big) + .05) * on;' });
    { const dm = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); dm.onBeforeCompile = (q) => { q.uniforms.uNow = U.uNow; q.vertexShader = q.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aE; uniform float uNow;').replace('#include <begin_vertex>', '#include <begin_vertex>\nfloat bornP = clamp((uNow - aE.x) / .012 + .5, 0., 1.); transformed.y *= max(bornP, .001);'); }; pins.customDepthMaterial = dm; }
    pins.frustumCulled = false; pins.castShadow = true; pins.receiveShadow = true; G.add(pins);

    /* the comb: one steel tooth per kind, longest for the loudest, and the bed the works stand on */
    const cy = Math.cos(COMB) * (R + 0.16), cz = Math.sin(COMB) * (R + 0.16), root = new THREE.Vector3(0, cy - 0.35, cz + 3.1), teeth = new THREE.InstancedMesh(new RoundedBox(LW * 0.7, 0.13, 1, 0.04, 2).translate(0, 0, -0.5), steel(0xa9b5c0, .34), nk); teeth.castShadow = teeth.receiveShadow = true; teeth.frustumCulled = false; box3.add(teeth);
    const bend = new Float32Array(nk), setTeeth = () => { for (let i = 0; i < nk; i++) { o3.position.set(X(i), root.y, root.z); const L = Math.hypot(root.z - cz, root.y - cy); o3.rotation.set(Math.atan2(cy + 0 - root.y, root.z - cz) + bend[i], 0, 0); o3.scale.set(1, 1, L); o3.updateMatrix(); teeth.setMatrixAt(i, o3.matrix); } teeth.instanceMatrix.needsUpdate = true; };
    mesh(new RoundedBox(14.4, 0.7, 1.5, 0.12), steel(0x7a8692, .3)).position.set(0, root.y - 0.42, root.z + 0.55);
    { const o = new THREE.Object3D(), b = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.2, 0.2, 0.2, 6), steel(0xd8e1e9, .2), 5); for (let i = 0; i < 5; i++) { o.position.set((i - 2) * 3.1, root.y + 0.02, root.z + 0.7); o.updateMatrix(); b.setMatrixAt(i, o.matrix); } b.castShadow = true; box3.add(b); }
    const bedY = -R - 1.5, bedM = steel(0x1b2127, .42); mesh(new RoundedBox(19.4, 0.9, 14.6, 0.25), bedM).position.set(0, bedY, 0.9);
    mesh(new RoundedBox(13.6, root.y - bedY - 0.7, 0.9, 0.12), steel(0x39434d, .36)).position.set(0, (root.y + bedY) / 2 - 0.3, root.z + 0.7);
    for (const s of [-1, 1]) { const sh = new THREE.Shape(); sh.moveTo(-1.9, bedY + 0.4); sh.lineTo(1.9, bedY + 0.4); sh.lineTo(0.95, -0.2); sh.absarc(0, 0, 0.98, -0.2, Math.PI + 0.2); sh.closePath(); const g = new THREE.ExtrudeGeometry(sh, { depth: 0.55, bevelEnabled: true, bevelSize: 0.07, bevelThickness: 0.07, bevelSegments: 2 }); g.rotateY(Math.PI / 2); mesh(g, steel(0x515c67, .32)).position.x = s * 8.35 - 0.28; }
    const fl = mesh(new THREE.CircleGeometry(46, 48).rotateX(-Math.PI / 2), hook(new THREE.MeshStandardMaterial({ color: 0x06080b, roughness: .5, metalness: .2, envMapIntensity: .12 }), { vHead: 'varying vec2 vF;', vMain: 'vF = position.xz;', fHead: 'varying vec2 vF;', fColor: 'diffuseColor.rgb *= 1. - smoothstep(8., 34., length(vF));' })); fl.position.y = bedY - 0.46; fl.castShadow = false;

    /* labels: they ride on the drum and wait while their side is turned away */
    const tags = [], rows = j.kinds.map((k, i) => { const t = { el: tag(k.name, '#B9C6D2'), p: new THREE.Vector3(X(i), root.y - 0.6, root.z + 1.3), hide: true, k: k.id }; tags.push(t); return t; });
    const yt = yearsA.map(([y, a]) => { const t = { el: tag('<i>' + y + '</i>', '#8B98A5'), p: new THREE.Vector3(), hide: true, a }; tags.push(t); return t; });
    const best = { el: tag('<b></b>', '#fff'), p: new THREE.Vector3(), hide: true }; tags.push(best);
    let kind = '', rot = 0, bi = -1; const cam = new THREE.Vector3(0, 6, 40), loc = (x, a, r) => new THREE.Vector3(x, Math.cos(a) * r, Math.sin(a) * r), seen = (a, r = R) => { const p = loc(0, a, r); return (cam.y - p.y) * Math.cos(a) + (cam.z - p.z) * Math.sin(a) > 3; };
    const crown = () => {      // the loudest one on the side you can see
      let b = -1; ev.forEach((e, i) => { if ((!kind || e.k === kind) && tm[i] <= U.uNow.value + 0.001 && seen(aOf(tm[i]) + rot) && (b < 0 || e.loud > ev[b].loud)) b = i; });
      bi = b; if (b < 0) return; const s = by[ev[b].k].name + ' ' + H.md(ev[b].d) + ', ' + ev[b].d.slice(0, 4) + ': ' + times(ev[b].loud); if (s !== best.s) { best.s = s; best.el.querySelector('b').textContent = s; best.w = null; }
    };
    const label = () => { const show = kind ? [by[kind].i] : phone ? [0, 2] : [0, 1, 2, 3, nk - 1]; rows.forEach((r, i) => { r.hide = !show.includes(i); }); }; label();
    pickKind = (id) => { kind = id; if (id) U.uKind.value = by[id].i; label(); best.s = ''; crown(); if (still) { U.uDim.value = id ? 1 : 0; ctx.redraw(); } };
    const M = 120, fmt = (i) => { const d = new Date((t0 + (t1 - t0) * i / (M - 1)) * 864e5); return H.MON[d.getUTCMonth()] + ' ' + d.getUTCFullYear(); };
    let to = 1, now = first ? 0.55 : 1, hot = -1; const put1 = () => { U.uNow.value = now >= 0.999 ? 1.05 : now; };
    put1(); scrub({ label: 'Replay', n: M, walk: true, fmt, on: (i) => { to = i / (M - 1); if (still) { now = to; put1(); ctx.redraw(); } } });
    const picks = () => ev.map((e, i) => [e, i]).filter(([e, i]) => (!kind || e.k === kind) && tm[i] <= U.uNow.value && seen(aOf(tm[i]) + rot)).map(([e, i]) => ({ i, at: () => loc(X(by[e.k].i), aOf(tm[i]) + rot, R + hgt[i]), color: e.p5 >= 0 ? UP : DN,
      kick: wd(e.d) + ' ' + H.md(e.d) + ', ' + e.d.slice(0, 4) + ' · ' + clock(e.t) + ' ET', title: by[e.k].name, note: [e.note, e.with ? 'Same minute: ' + e.with.map((w) => (by[w] || { name: w }).name).join(', ') : ''].filter(Boolean).join('. ') || 'NQ swung ' + times(e.loud) + ' as far as in a normal 5 minutes.',
      rows: [['High to low, 5 minutes', H.pts(e.pts, 0) + ' points'], ['Against normal', times(e.loud)], ['Net, after 5 minutes', sgn(e.p5) + '%'], ['Net, after an hour', sgn(e.p60) + '%']] }));
    let acc = 1, t2 = 0, lastRot = 9; void hot;
    return { scene, camera, target: new THREE.Vector3(0, (phone ? -0.1 : -0.4) + poster(-3), 0), tags, picks, frame: { w: phone ? 10.2 : 11, h: phone ? 9.4 : 9.6 }, passes: [new Grade({ exposure: 1.2 })],
      update(t, dt, c) {
        if (dt && now !== to) { const d = to - now, k = 1 - Math.exp(-dt * (first && t < 1.5 ? 5 : 10)); now = Math.abs(d) < 0.0006 ? to : now + d * k; put1(); acc = 1; }
        t2 += dt || 0; rot = (1 - now) * TURN + (calm || still ? 0 : Math.sin(t2 * 0.35) * 0.05); G.rotation.x = rot; cam.copy(c.position);
        U.uDim.value += ((kind ? 1 : 0) - U.uDim.value) * (dt ? 1 - Math.exp(-dt * 8) : 1);
        /* a pin that passes the comb lifts its tooth */
        for (let i = 0; i < nk; i++) bend[i] *= dt ? Math.exp(-dt * 14) : 0; for (let i = 0; i < N; i++) { const da = aOf(tm[i]) + rot - COMB; if (Math.abs(da) < 0.05 && tm[i] <= U.uNow.value) { const q = by[ev[i].k].i; bend[q] = Math.max(bend[q], Math.min(0.55, hgt[i] * 0.34) * (1 - Math.abs(da) / 0.05)); } } setTeeth();
        if (Math.abs(rot - lastRot) > 0.004 || t < 1.5) { key.call(); lastRot = rot; }
        acc += dt || 1; if (acc > 0.2) { acc = 0; crown(); }
        best.hide = bi < 0 || t < 1; if (bi >= 0) best.p.copy(loc(X(by[ev[bi].k].i), aOf(tm[bi]) + rot, R + hgt[bi] + 0.15));
        for (const y of yt) { y.p.copy(loc(13.4 / 2 + 0.7, y.a + rot, R + 0.3)); y.hide = t < 1 || !seen(y.a + rot, R + 0.6); }
      } };
  },
};
boot(hub);
