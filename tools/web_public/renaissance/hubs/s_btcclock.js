/* Data hub "Bitcoin by the clock" (night-1228, newhubs). A 24-hour watch that IS the data (nq/hubs/btcclock.json, tools/hubs/btcclock_build.py):
 * noon at the top, midnight at the bottom, New York time. Seven rings of steel batons = the seven weekdays (Monday outside, Sunday inside);
 * a baton's height = how far bitcoin usually moves in that hour. Bare steel = its direction is luck. Only an hour that beat luck is lit.
 * The slider turns the hand; the thin second hand runs on real time. */
import { boot, maybe, put, H, THREE } from './hubs.js?v=12';
import { studio, Grade, backdrop } from './film.js?v=1';
import { filmed } from './filmkit.js?v=6';
import { phone, sentence, rows, print, patch, day, hour, sg, FONT } from './nh_kit.js?v=2';

const TAU = Math.PI * 2, R0 = 1.32, DR = 0.37, LIT = '#FF7A52', LUME = new THREE.Color(1.0, 0.17, 0.05);
const ang = (h) => (h - 12) / 24 * TAU, pol = (r, a, y = 0) => new THREE.Vector3(Math.sin(a) * r, y, -Math.cos(a) * r);

/** one applied marker: four walls and a roof with a ridge along the spoke, so one side always catches the light */
function baton() {
  const x = 0.5, X = 0.44, y = 0.84, Z = 0.42, q = [], tri = (a, b, c) => q.push(...a, ...b, ...c), quad = (a, b, c, d) => { tri(a, b, c); tri(a, c, d); };
  const lo = [[-x, 0, 0.5], [x, 0, 0.5], [x, 0, -0.5], [-x, 0, -0.5]], hi = [[-X, y, Z + 0.04], [X, y, Z + 0.04], [X, y, -Z - 0.04], [-X, y, -Z - 0.04]], a = [0, 1, 0.34], b = [0, 1, -0.34];
  for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; quad(lo[i], lo[j], hi[j], hi[i]); }
  tri(hi[0], hi[1], a); quad(hi[1], hi[2], b, a); tri(hi[2], hi[3], b); quad(hi[3], hi[0], a, b);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(q, 3)); g.computeVertexNormals(); return g;
}
const hub = {
  id: 'btcclock', still: 9, clear: 0x000000,
  bloom: { strength: 0.13, radius: 0.4, threshold: 1.0 },
  orbit: { yaw: 0.3, pitch: 1.02, dist: 24, minPitch: 0.25, maxPitch: 1.5, drift: 0.09 },
  async data() {
    const d = await maybe('../../nq/hubs/btcclock.json');
    if (!d || (d.hours || []).length !== 24 || (d.cells || []).length !== 7) throw new Error('no signal or no file yet. Open it again in a minute.');
    return { d };
  },
  text({ d }) {
    const real = d.hours.filter((h) => h.real), b = d.busy;
    sentence(d.one);
    put('big', real.length + ' of 24'); put('bigK', 'hours beat luck');
    put('mv', b.x + '×'); put('mvK', 'More movement at ' + hour(b.h) + ' than at ' + hour(b.quiet));
    put('wk', Math.round((1 - d.weekend) * 100) + '%'); put('wkK', 'Quieter on a weekend day');
    put('dd', d.week.filter((w) => w.real).length + ' of 7'); put('ddK', 'Weekdays beat luck');
    const tone = (q) => (q.real ? 'good' : 'dim');
    rows('hours', d.hours.slice().sort((x, y) => x.luck - y.luck).slice(0, 5).map((q) => [hour(q.h) + ' to ' + hour((q.h + 1) % 24), 'up ' + q.up.toFixed(0) + ' of 100 times · ' + (q.real ? 'beats luck' : 'luck'), sg(q.avg), tone(q)]));
    rows('week', d.week.map((q) => [q.d, 'up ' + q.up.toFixed(0) + ' of 100 · ' + (q.real ? 'beats luck' : 'luck'), sg(q.avg), tone(q)]));
    rows('after', d.after.map((q) => [q.k, q.avg == null ? 'too few to say' : 'the ' + q.then + ' was up ' + q.up + ' of 100, normally ' + q.bup + ' · ' + H.int(q.n) + ' cases · ' + (q.real ? 'beats luck' : 'luck or not steady'), q.avg == null ? '—' : sg(q.avg), tone(q)]));
    const best = Math.max(...d.hours.filter((h) => h.real).map((h) => Math.abs(h.avg)), ...d.after.filter((q) => q.real).map((q) => Math.abs(q.avg)), 0), rt = 2 * d.fee;
    put('means', 'Do not pick a time of day to buy bitcoin. ' + (best < rt ? 'Even the best pattern here averages ' + best.toFixed(2) + '%, less than the ' + rt.toFixed(1) + '% a small buy and sell costs.' : 'The best pattern here averages ' + best.toFixed(2) + '% against ' + rt.toFixed(1) + '% in fees. It was the biggest of many looks, so expect less.')
      + ' If you hold it, expect the big swings around ' + hour(d.busy.h) + ' New York time.');
    put('src', 'Source: ' + d.source + ', ' + H.int(d.n_hours) + ' hours from ' + day(d.from) + ' to ' + day(d.to) + '. Luck is worked out for the best of all looks together, and a pattern must point the same way before and after ' + day(d.split) + '. Fee: ' + d.fee + '% a side, a market order at a small size (Kraken Pro, July 2026).');
  },
  build(ctx, { d }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(28, 1, 0.1, 400), lite = ctx.lite;
    backdrop(scene, 0x000000, 0x020303);
    scene.environment = studio(ctx.renderer, { keyK: 5, rim: 0xe8f0ff, rimK: 6, fill: 0x8fa3b5, fillK: 1.3, room: 0x050709 });
    const sun = new THREE.DirectionalLight(0xffffff, 0.35); sun.position.set(-5, 10, 3); scene.add(sun);
    const RO = R0 + 7 * DR, busy = d.busy.h, realH = d.hours.filter((h) => h.real).map((h) => h.h), start = realH.length ? realH[0] : busy;
    const U = { uHand: { value: ang(start + 0.5) }, uIn: { value: 0 } };

    /* the dial: black steel brushed outward from the middle, so the light stands on it as two bright fans */
    const dial = new THREE.Mesh(new THREE.CircleGeometry(5.08, lite ? 96 : 180), patch(new THREE.MeshStandardMaterial({ color: 0x050608, metalness: 0.9, roughness: 0.42 }), { key: 'bk-dial', uniforms: U,
      vdecl: 'varying vec3 vWp;', vert: 'vWp = (modelMatrix * vec4(position, 1.0)).xyz;', fdecl: 'varying vec3 vWp; uniform float uHand; float hq(float x){ return fract(sin(x * 127.1) * 43758.5453); }',
      glow: `vec2 q = vWp.xz; float r = length(q), a = atan(q.x, -q.y); vec3 V = normalize(cameraPosition - vWp), Lk = normalize(vec3(-.55, .72, .42)); vec3 T = vec3(-cos(a), 0., -sin(a)); vec3 Hh = normalize(V + Lk);
        float an = a * 220.; float grain = mix(hq(floor(an)), hq(floor(an) + 1.), fract(an)); float th = dot(T, Hh); float fan = pow(max(0., 1. - th * th), 60.);
        totalEmissiveRadiance += vec3(.17, .19, .22) * fan * (.55 + .75 * grain) * smoothstep(.2, 1.4, r) * .3;
        float da = abs(mod(a - uHand + 9.4248, 6.2832) - 3.1416); totalEmissiveRadiance += vec3(.30, .32, .36) * (1. - smoothstep(.0, .131, da)) * smoothstep(1.0, 1.35, r) * (1. - smoothstep(${RO.toFixed(2)}, ${(RO + 0.12).toFixed(2)}, r)) * .22;` }));
    dial.rotation.x = -Math.PI / 2; scene.add(dial);
    const S = phone() ? 1536 : 2048, ink = print(S, S, (g, w) => {
      const c = w / 2, k = w / 10.2; g.translate(c, c); g.lineCap = 'butt';
      const tick = (a, r0, r1, wd, al) => { g.strokeStyle = 'rgba(232,238,244,' + al + ')'; g.lineWidth = wd * k; g.beginPath(); g.moveTo(Math.sin(a) * r0 * k, -Math.cos(a) * r0 * k); g.lineTo(Math.sin(a) * r1 * k, -Math.cos(a) * r1 * k); g.stroke(); };
      for (let i = 0; i < 288; i++) { const q = i % 12 === 0, m = i % 3 === 0; tick(i / 288 * TAU, q ? 4.74 : m ? 4.84 : 4.9, 4.98, q ? 0.03 : 0.012, q ? 0.95 : m ? 0.7 : 0.4); }
      g.strokeStyle = 'rgba(232,238,244,.5)'; g.lineWidth = 0.012 * k; g.beginPath(); g.arc(0, 0, 4.98 * k, 0, TAU); g.stroke();
      for (let i = 0; i <= 7; i++) { g.strokeStyle = 'rgba(200,212,224,.16)'; g.lineWidth = 0.008 * k; g.beginPath(); g.arc(0, 0, (R0 + i * DR) * k, 0, TAU); g.stroke(); }
      g.fillStyle = '#EDF2F6'; g.textAlign = 'center'; g.textBaseline = 'middle';
      for (let h = 0; h < 24; h++) { const a = ang(h), big = h % 6 === 0, r = 4.37; g.font = (big ? '600 ' : '400 ') + (big ? 0.4 : 0.27) * k + 'px ' + FONT; g.globalAlpha = big ? 1 : 0.72; g.fillText(String(h % 12 || 12), Math.sin(a) * r * k, -Math.cos(a) * r * k + 0.02 * k); }
      g.globalAlpha = 1;
    }, ctx.renderer);
    const face = new THREE.Mesh(new THREE.PlaneGeometry(10.2, 10.2), new THREE.MeshBasicMaterial({ map: ink, transparent: true, depthWrite: false, color: 0xbfc6cc })); face.rotation.x = -Math.PI / 2; face.position.y = 0.012; face.renderOrder = 2; scene.add(face);

    /* the case: a turned steel ring with a polished bevel, a reeded edge like a coin, the crown at the side */
    const prof = [[5.06, -0.02], [5.06, 0.34], [5.12, 0.46], [5.24, 0.5], [5.62, 0.44], [5.78, 0.3], [5.8, 0.2], [5.8, -0.5], [5.7, -0.66], [5.2, -0.7]].map((p) => new THREE.Vector2(p[0], p[1]));
    const steel = patch(new THREE.MeshStandardMaterial({ color: 0xb9c0c7, metalness: 1, roughness: 0.16, side: THREE.DoubleSide }), { key: 'bk-case', vdecl: 'varying vec3 vLp;', vert: 'vLp = position;', fdecl: 'varying vec3 vLp; float hs(float x){ return fract(sin(x * 91.7) * 43758.5453); }',
      rough: 'float rr = length(vLp.xz), br = smoothstep(5.24, 5.3, rr) * (1. - smoothstep(5.56, 5.62, rr)); roughnessFactor = mix(roughnessFactor, .36, br);' });
    const casing = new THREE.Mesh(new THREE.LatheGeometry(prof, lite ? 120 : 220), steel); scene.add(casing);
    const nr = lite ? 150 : 300, reed = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.052, 0.052, 0.6, 8, 1, true), new THREE.MeshStandardMaterial({ color: 0xa9b1b8, metalness: 1, roughness: 0.2 }), nr), O = new THREE.Object3D();
    for (let i = 0; i < nr; i++) { O.position.copy(pol(5.8, i / nr * TAU, -0.16)); O.rotation.set(0, 0, 0); O.scale.set(1, 1, 1); O.updateMatrix(); reed.setMatrixAt(i, O.matrix); } scene.add(reed);
    const crown = new THREE.Group(), cr = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.36, 0.5, 40), steel); crown.add(cr);
    const teeth = new THREE.InstancedMesh(new THREE.BoxGeometry(0.05, 0.48, 0.05), new THREE.MeshStandardMaterial({ color: 0xc3cad0, metalness: 1, roughness: 0.18 }), 30); for (let i = 0; i < 30; i++) { const a = i / 30 * TAU; O.position.set(Math.cos(a) * 0.37, 0, Math.sin(a) * 0.37); O.rotation.set(0, -a, 0); O.updateMatrix(); teeth.setMatrixAt(i, O.matrix); } crown.add(teeth);
    crown.rotation.z = Math.PI / 2; crown.position.set(6.12, -0.14, 0); scene.add(crown);

    /* 168 batons: seven weekdays times 24 hours, wedge cut, so the rings close like a turbine */
    const N = 168, geo = baton();
    const top = Math.max(...d.cells.flat()), hOf = (v) => v / top * 0.95, meta = [];
    const aA = new Float32Array(N), aL = new Float32Array(N), aT = new Float32Array(N);
    const mat = patch(new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 1, roughness: 0.27, envMapIntensity: 1.35 }), { key: 'bk-bat', uniforms: U,
      vdecl: 'attribute float aA; attribute float aL; attribute float aT; uniform float uHand; uniform float uIn; varying float vL; varying float vH; varying float vN; varying float vS;',
      vert: 'float gw = smoothstep(0., 1., clamp(uIn * 1.7 - aT * .7, 0., 1.)); transformed.y *= max(gw, .004); vH = position.y; vN = normal.y; vL = aL; float da = abs(mod(aA - uHand + 9.4248, 6.2832) - 3.1416); vS = 1. - smoothstep(.06, .14, da);',
      fdecl: 'varying float vL; varying float vH; varying float vN; varying float vS;',
      color: 'diffuseColor.rgb *= mix(.16, 1., pow(clamp(vH, 0., 1.), 1.4)); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(1., .22, .14), vL * .85);',
      glow: `vec3 lume = vec3(1.0, .055, .018); totalEmissiveRadiance += lume * vL * (step(.4, vN) * 1.25 + (1. - step(.4, vN)) * pow(clamp(vH, 0., 1.), 3.) * .5); totalEmissiveRadiance += vec3(.42, .46, .52) * vS * (1. - vL) * (step(.4, vN) * .5 + (1. - step(.4, vN)) * pow(clamp(vH, 0., 1.), 3.) * .22);` });
    const bat = new THREE.InstancedMesh(geo, mat, N); bat.frustumCulled = false;
    for (let w = 0; w < 7; w++) for (let h = 0; h < 24; h++) { const i = w * 24 + h, ring = 6 - w, r = R0 + (ring + 0.5) * DR, a = ang(h + 0.5), v = d.cells[w][h], ht = hOf(v);
      O.position.copy(pol(r, a, 0)); O.rotation.set(0, -a, 0); O.scale.set(r * TAU / 24 * 0.8, ht, DR * 0.84); O.updateMatrix(); bat.setMatrixAt(i, O.matrix); aA[i] = a; aL[i] = d.hours[h].real ? 1 : 0; aT[i] = h / 24; meta.push({ w, h, ht, r, a, v }); }
    geo.setAttribute('aA', new THREE.InstancedBufferAttribute(aA, 1)); geo.setAttribute('aL', new THREE.InstancedBufferAttribute(aL, 1)); geo.setAttribute('aT', new THREE.InstancedBufferAttribute(aT, 1)); scene.add(bat);

    /* the hands: a faceted steel hour hand over the batons, a hair-thin red second hand, the hub cap */
    const bladeG = (len, w, t, tail) => { const g = new THREE.BufferGeometry(), v = [[0, 0, tail], [-w, 0, 0], [0, t, 0], [w, 0, 0], [-w * 0.42, 0, -len * 0.9], [0, t * 0.7, -len * 0.9], [w * 0.42, 0, -len * 0.9], [0, 0, -len]], f = [[0, 2, 1], [0, 3, 2], [1, 2, 5], [1, 5, 4], [2, 3, 6], [2, 6, 5], [4, 5, 7], [5, 6, 7]];
      g.setAttribute('position', new THREE.Float32BufferAttribute(f.flatMap((q) => q.flatMap((i) => v[i])), 3)); g.computeVertexNormals(); return g; };
    const handM = new THREE.MeshStandardMaterial({ color: 0xf2f6fa, metalness: 1, roughness: 0.2, envMapIntensity: 1.6, side: THREE.DoubleSide });
    const hand = new THREE.Mesh(bladeG(4.02, 0.17, 0.09, 0.95), handM); hand.position.y = 1.06; scene.add(hand);
    const sec = new THREE.Group(), secM = new THREE.MeshStandardMaterial({ color: 0xff1808, emissive: 0xff1004, emissiveIntensity: 0.7, metalness: 0.2, roughness: 0.4 });
    const s1 = new THREE.Mesh(new THREE.BoxGeometry(0.026, 0.02, 5.6), secM); s1.position.z = -2.0; const s2 = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.03, 32), secM); s2.position.z = 0.62; sec.add(s1, s2); sec.position.y = 1.2; scene.add(sec);
    const cap = new THREE.Mesh(new THREE.LatheGeometry([[0, 0.12], [0.09, 0.12], [0.17, 0.07], [0.2, 0], [0.2, -0.12], [0.3, -0.16], [0.32, -0.22], [0.34, -1.25]].map((p) => new THREE.Vector2(p[0], p[1])), 48), handM); cap.position.y = 1.24; scene.add(cap);

    /* the glass: almost nothing, only the window it mirrors and its thin edge */
    const glass = new THREE.Mesh(new THREE.SphereGeometry(9.2, lite ? 48 : 96, 24, 0, TAU, 0, Math.asin(5.12 / 9.2)), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec3 vW; varying vec3 vN; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(position); gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: `varying vec3 vW; varying vec3 vN; void main(){ vec3 V = normalize(cameraPosition - vW), n = normalize(vN), R = reflect(-V, n); float f = pow(1. - max(dot(n, V), 0.), 4.);
        vec2 q = R.xz / max(R.y, .05) - vec2(-.62, -.52); q = mat2(.94, .34, -.34, .94) * q; vec2 b = smoothstep(vec2(.36, .25), vec2(.33, .22), abs(q)); float bar = smoothstep(.012, .022, abs(q.x)) * smoothstep(.012, .022, abs(q.y));
        gl_FragColor = vec4(vec3(.72, .82, 1.) * (b.x * b.y * bar * .055 + f * .10), 1.); }` }));
    glass.position.y = 0.44 - Math.cos(Math.asin(5.12 / 9.2)) * 9.2; glass.renderOrder = 5; scene.add(glass);

    let H0 = start; const tagOf = (html, h, key) => ({ el: ctx.tag(html, key ? LIT : '#DDE6EE', ''), h, key: true, p: pol(RO + 0.35, ang(h + 0.5), 1.1) });
    const tags = [], note = {}; if (realH.length) note[realH[0]] = 'beats luck'; if (note[busy] == null) note[busy] = 'moves most'; if (note[d.busy.quiet] == null) note[d.busy.quiet] = 'moves least';
    for (const h in note) { const g = tagOf('<b></b><i></i>', +h, note[h] === 'beats luck'); g.el.querySelector('b').textContent = hour(+h); g.el.querySelector('i').textContent = ' ' + note[h]; tags.push(g); }
    const detail = (h, p) => { const q = d.hours[h]; return { h, p, kick: 'New York time', title: hour(h) + ' to ' + hour((h + 1) % 24), color: q.real ? LIT : '#DDE6EE',
      rows: [['Usual move', q.size.toFixed(2) + '%'], ['On average', sg(q.avg)], ['Up', q.up.toFixed(0) + ' of 100 times'], ['Luck', q.luck >= 0.995 ? 'all of it' : q.luck < 0.005 ? 'under 1 in 200' : Math.round(q.luck * 100) + ' in 100'], ['Hours counted', H.int(q.n)]],
      note: q.real ? 'A real lean, and far too small to pay the fees.' : 'Its direction is luck. Only the size of the move is real.' }; };
    const picks = meta.map((m) => detail(m.h, pol(m.r, m.a, m.ht)));
    let goal = ang(start + 0.5), now = goal;
    const sc = ctx.scrub({ walk: true, label: 'Hour in New York', n: 24, value: start, fmt: (h) => hour(h) + ' · ' + sg(d.hours[h].avg), on: (h) => { H0 = h; goal = ang(h + 0.5); if (ctx.redraw) { now = goal; ctx.redraw(); } } });
    return filmed({
      scene, camera, target: new THREE.Vector3(0.1, 0, 0.1), tags, picks, passes: [new Grade({ exposure: 1.15, vignette: 0.3 })], frame: { w: 6.05, h: phone() ? 5.5 : 5.7 },
      onPick: (it) => { if (it) { goal = ang(it.h + 0.5); sc && sc.value(it.h); } },
      update(t, dt) {
        const e = dt ? 1 - Math.exp(-dt * 6) : 1; now += (goal - now) * e; U.uIn.value = H.ease((t - 0.15) / 2.0);
        const a = now + (1 - H.ease((t - 0.1) / 2.2)) * -5.2; U.uHand.value = a; hand.rotation.y = -a;
        const s = ctx.still ? 34 : (Date.now() / 1000) % 60; sec.rotation.y = -(Math.floor(s * 6) / 6) / 60 * TAU + Math.PI;
        for (const g of tags) g.hide = t < 2;
      },
    }, { redraw: ctx.redraw });
  },
};
boot(hub);
