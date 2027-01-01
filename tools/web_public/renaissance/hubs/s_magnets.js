/* Data hub magnets (wave 12-26, lane d-profile; picture rebuilt night-1228, looks-a): old NQ highs, lows and gaps as ring magnets on a steel rod.
 * Each ring floats at its real price (one scale all the way up; nq/hubs/magnets.json, tools/hubs/magnets_build.py), the white blade is price now, and the front of
 * every rim is a gauge: lit right across = reached within a week 100 times in 100. Near rings are almost full, far ones almost dark: distance decides, the level does not.
 * The slider replays the years: price moves, a ring appears on the day its level was made and flashes out on the day price came back. */
import { boot, json, put, H, THREE } from './hubs.js?v=13';
import { studio, Grade, backdrop } from './film.js?v=1';
import { turn, sun, hook, poster } from './look_kit.js?v=2';
import { el, pairs, pct, reg, day, ask, firstOpen } from './price_kit.js?v=4';

reg('magnets');
const NAME = ['Day high', 'Day low', 'New York gap', 'Weekend gap', 'Busiest price'], KEY = { high: 0, low: 1, gap: 2, week: 3, poc: 4 };
const COL = ['#22E6F2', '#FF4A6E', '#8A7BFF', '#8A7BFF', '#4C8DFF'];
const PHONE = innerWidth < 900;
const pts = (o) => H.pts(Math.abs(o.pts), Math.abs(o.pts) < 100 ? 2 : 0) + (o.pts > 0 ? ' up' : ' down');
const inWeek = (o) => pct(o.p[1]);

const hub = {
  id: 'magnets', still: 8, clear: 0x010205,
  bloom: { strength: 0.34, radius: 0.55, threshold: 0.8 },
  orbit: { yaw: 0.3, pitch: 0.2, dist: 60, minPitch: -0.12, maxPitch: 1.2, drift: 0.1 },
  async data() { const d = await json('../../nq/hubs/magnets.json'); if (!d.wire || !d.wire.length) throw new Error('no price line in magnets.json'); return d; },
  one: (d) => d.one,
  text(d) {
    const w = d.pool[1], c = d.open.reduce((a, b) => (Math.abs(b.pts) < Math.abs(a.pts) ? b : a)), lg = d.longest, by = (h) => (h === 1 ? 'Next session' : h === 5 ? 'One week' : h === 20 ? 'One month' : h === 60 ? 'Three months' : 'One year');
    put('big', pct(w[1])); put('asof', day(d.asof));
    put('near', pts(c)); put('nearK', 'Closest untouched'); put('open', H.int(d.open_n) + ' of ' + H.int(d.levels)); put('long', H.int(lg.w) + ' sessions'); put('longK', 'Longest wait');
    const same = Math.abs(w[1] - w[2]) <= d.pm;
    put('mean1', (same ? 'No. ' : 'Yes, a little. ') + 'Within a week price was back at an old high or low ' + (w[1] * 100).toFixed(1) + '% of the time. A price just as far on the other side, where nothing had happened, was reached ' + (w[2] * 100).toFixed(1) + '% of the time.');
    pairs(document.getElementById('mgPool'), d.pool.map((r) => ({ k: by(r[0]), n: 'n ' + H.int(r[3]), a: r[1], b: r[2] })), ['Old high or low', 'Same distance, other side', 1]);
    pairs(document.getElementById('mgKinds'), Object.values(d.kinds).map((k) => ({ k: k.name, n: 'n ' + H.int(k.back[1][3]), a: k.back[1][1], b: k.back[1][2] })), ['Back within a week', 'Same distance, other side', 1]);
    const A = d.ages, any = A.some((r) => Math.abs(r[1] - r[2]) > r[4]);
    put('mean2', (any ? 'One age group stands out below. ' : 'No. ') + 'Every evening since 2022, each untouched high and low up to three usual days away was checked: was it reached in the next week, against how often price goes that far that way.');
    pairs(document.getElementById('mgAges'), A.map((r) => ({ k: r[0][0].toUpperCase() + r[0].slice(1), n: '±' + Math.round(r[4] * 100) + ' points', a: r[1], b: r[2] })), ['Untouched level', 'Any price that far']);
    put('mean3', 'Use an old high or low as a place on the map, not as a reason for a trade. Distance sets the odds: over the next week NQ reached a price half a usual day above it ' + pct(d.grid.up[5][1]) + ' of the time, one day above ' + pct(d.grid.up[10][1]) + ', two days above ' + pct(d.grid.up[20][1]) + '.' + (same && !any ? ' Its age and its name changed nothing we could measure.' : ''));
    put('src', d.src + '. ' + H.int(d.levels) + ' levels over ' + H.int(d.sessions) + ' sessions, ' + day(d.since) + ' to ' + day(d.asof) + '. A usual day is the average range of the last 20 sessions, ' + H.int(d.adr) + ' points now.');
    const odds = (px) => { const x = Math.min(8, Math.abs(px - d.now) / d.adr) / d.grid.step, a = Math.floor(x), G = px >= d.now ? d.grid.up : d.grid.dn, g = G[a], h = G[Math.min(G.length - 1, a + 1)]; return g.map((v, i) => v + (h[i] - v) * (x - a)); };
    ask(document.getElementById('mgAsk'), d.now + Math.round(d.adr / 50) * 25, 25, (v) => { const p = odds(v), m = Math.abs(v - d.now);
      return [pct(p[0]) + ' next session, ' + pct(p[1]) + ' in a week', H.int(m) + ' points ' + (v >= d.now ? 'up' : 'down') + ' is ' + (m / d.adr).toFixed(1) + ' usual days. Within a month: ' + pct(p[2]) + '. That is how often NQ went that far that way since 2021 (n ' + H.int(d.grid_n[1]) + '), counted from the last close.']; });
    const ul = document.getElementById('mgList'); if (!ul) return;
    const near = [...d.open.filter((o) => o.pts > 0).slice(-4), null, ...d.open.filter((o) => o.pts < 0).slice(0, 4)];
    for (const o of near) {
      const li = el('li', o ? '' : 'now');
      if (!o) li.append(el('b', '', H.pts(d.now)), el('b', '', 'price now'));
      else li.append(el('b', '', H.pts(o.px)), el('b', '', inWeek(o)), el('span', '', NAME[KEY[o.k]] + ' · ' + H.md(o.d) + ' · ' + pts(o)), el('span', '', 'within a week'));
      ul.append(li);
    }
  },
  build(ctx, d) {
    const { lite, still } = ctx, scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(26, 1, 1, 400), N = d.sessions, S = 1 / 190, RO = 4.7, TH = 0.25, TOP = 7.6, BOT = -16.6;      // S: one unit = 190 points, the same all the way up
    let calm = false; try { calm = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ }
    backdrop(scene, 0x04080d, 0x000000).scale?.setScalar(1.6); scene.environment = studio(ctx.renderer, { keyK: 8, rim: 0xbfe2ff, rimK: 12, fill: 0x5f86a8, fillK: 1.1, room: 0x04070b });
    const key = sun(ctx.renderer, scene, { from: [-14, 24, 20], to: [0, -5, 0], size: 15, k: 1.7, map: lite ? 1024 : 2048, soft: 3, nb: 0.03, bias: -0.0005 });
    const steel = (c, rough, o = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: rough, metalness: 1, ...o }), G = new THREE.Group(); scene.add(G);
    const mesh = (g, m) => { const x = new THREE.Mesh(g, m); x.castShadow = x.receiveShadow = true; G.add(x); return x; };
    const U = { uOff: { value: 0 }, uFace: { value: 0 } }, C = COL.map((c) => new THREE.Color(c));

    /* the rod: ground steel, a cut mark every 100 points and a deep one every 500; the marks slide when the replay moves price */
    mesh(new THREE.CylinderGeometry(0.62, 0.62, TOP - BOT, lite ? 32 : 56, 1, true).translate(0, (TOP + BOT) / 2, 0), hook(steel(0x9aa7b3, .24), { u: U, vHead: 'varying vec3 vQ;', vMain: 'vQ = position;', fHead: 'varying vec3 vQ; uniform float uOff;',
      fColor: `float pr = (vQ.y + uOff) * 190.; float w1 = fwidth(pr); float m1 = 1. - smoothstep(4., 4. + w1 * 1.5, abs(fract(pr / 100. + .5) - .5) * 100.); float m5 = 1. - smoothstep(11., 11. + w1 * 1.5, abs(fract(pr / 500. + .5) - .5) * 500.); diffuseColor.rgb *= 1. - .85 * max(m1 * .6, m5);`, fRough: 'roughnessFactor = mix(roughnessFactor, .8, max(m1 * .6, m5));' }));
    mesh(turn([[0, 0], [0.62, 0], [0.98, 0.16], [1.08, 0.4], [1.08, 0.75], [0.9, 1.02], [0.5, 1.14], [0, 1.16]], lite ? 32 : 56, 0, Math.PI * 2, { open: true }).translate(0, TOP, 0), steel(0xd5dfe8, .18));
    mesh(turn([[0, 0], [6.7, 0], [7, 0.14], [7, 0.75], [6.8, 0.95], [2.1, 1.12], [1.6, 1.3], [1.2, 1.75], [0.62, 1.95], [0, 1.95]], lite ? 64 : 120, 0, Math.PI * 2, { open: true }).translate(0, BOT - 1.4, 0), steel(0x2a323a, .3));
    const fl = mesh(new THREE.CircleGeometry(48, 48).rotateX(-Math.PI / 2), hook(new THREE.MeshStandardMaterial({ color: 0x06080b, roughness: .45, metalness: .2, envMapIntensity: .12 }), { vHead: 'varying vec2 vF;', vMain: 'vF = position.xz;', fHead: 'varying vec2 vF;', fColor: 'diffuseColor.rgb *= 1. - smoothstep(6., 30., length(vF));' })); fl.position.y = BOT - 1.42; fl.castShadow = false;

    /* every level that was ever left waiting: born on its day, gone on the day price came back. The nearest ones of today carry their odds */
    const odds = (px) => { const x = Math.min(8, Math.abs(px - d.now) / d.adr) / d.grid.step, a = Math.floor(x), g = px >= d.now ? d.grid.up : d.grid.dn, h = g[Math.min(g.length - 1, a + 1)]; return g[a] ? g[a][1] + (h[1] - g[a][1]) * (x - a) : 0; };      // the same table the page's own calculator reads
    const L = d.open.map((o) => ({ o, k: KEY[o.k], px: o.px, a: o.t, b: 1e9, p: o.p[1] })), has = new Set(d.open.map((o) => KEY[o.k] + ':' + o.t));
    for (const [k, t, w, px, open] of d.loops) if (!(open && has.has(k + ':' + t))) L.push({ k, px, a: t, b: open ? 1e9 : t + w, p: open ? odds(px) : 0 });
    const MAX = L.length, rg = turn([[1.05, -TH / 2], [RO - 0.05, -TH / 2], [RO, -TH / 2 + 0.05], [RO, TH / 2 - 0.05], [RO - 0.05, TH / 2], [1.05, TH / 2], [1.0, TH / 2 - 0.05], [1.0, -TH / 2 + 0.05]], lite ? 56 : 96);
    const aR = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 4), 4), aS = new THREE.InstancedBufferAttribute(new Float32Array(MAX), 1); aR.setUsage(THREE.DynamicDrawUsage); aS.setUsage(THREE.DynamicDrawUsage); rg.setAttribute('aR', aR); rg.setAttribute('aS', aS);
    /* the front half of every rim is a gauge: lit from its left edge, all the way across = 100 in 100 */
    const rings = new THREE.InstancedMesh(rg, hook(steel(0x7d8a97, .25), { u: U, vHead: 'attribute vec4 aR; attribute float aS; varying vec4 vR; varying float vS; varying vec3 vQ;', vMain: 'vR = aR; vS = aS; vQ = position;', fHead: 'varying vec4 vR; varying float vS; varying vec3 vQ; uniform float uFace;',
      fColor: `float rr = length(vQ.xz), rim = smoothstep(${(RO - 0.06).toFixed(2)}, ${(RO - 0.02).toFixed(2)}, rr); float an = atan(vQ.z, vQ.x) - uFace; an = atan(sin(an), cos(an)); float g = an > 0. ? 1. - an / 3.14159 : 1. + an / 3.14159; float on = vR.w > 0. ? step(g, vR.w) : 0.; float turned = .86 + .14 * sin(rr * 15.); diffuseColor.rgb *= mix(turned, .35, rim);
        float edge = smoothstep(.34, .0, ${RO.toFixed(1)} - rr) * step(${(TH / 2 - 0.02).toFixed(3)}, vQ.y);`,
      fGlow: 'totalEmissiveRadiance += vR.rgb * (rim * (on * 1.25 + .03) + edge * on * .22) + vec3(1.) * vS;' }), MAX);
    rings.castShadow = rings.receiveShadow = true; rings.frustumCulled = false; G.add(rings);

    /* price now: a blade of white light round the rod, wider than any ring */
    const blade = mesh(turn([[1.0, -0.035], [RO + 1.1, -0.035], [RO + 1.16, 0], [RO + 1.1, 0.035], [1.0, 0.035]], lite ? 64 : 128), new THREE.ShaderMaterial({ vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `varying vec3 vP; void main(){ float r = length(vP.xz), a = atan(vP.x, vP.z), e = max(fwidth(r) * 3.4, .0001), g = .5 + .5 * cos(r * 20.94), fine = 1. - smoothstep(.35, 1.3, e * 3.);
        float s = pow(abs(cos(a - .9)), 14.) * .8 + pow(abs(cos(a + .5)), 30.) * .45, rim = smoothstep(${(RO + 1.02).toFixed(2)}, ${(RO + 1.1).toFixed(2)}, r), lip = smoothstep(.09, .0, abs(r - ${(RO + .93).toFixed(2)}));
        vec3 c = vec3(.075, .1, .125) * (1. + (g - .5) * 1.3 * fine) + vec3(.2, .27, .32) * s * (.65 + .35 * g * fine); gl_FragColor = vec4(mix(c * (1. - lip * .75), vec3(.62, .8, .92), rim), 1.); }` })); blade.castShadow = false;
    const halo = new THREE.Mesh(new THREE.RingGeometry(RO + 1.12, RO + 3.4, 72, 1).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, vertexShader: 'varying float vR; void main(){ vR = length(position.xz); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: `varying float vR; void main(){ float d = max(vR - ${(RO + 1.1).toFixed(1)}, 0.); gl_FragColor = vec4(vec3(.5, .8, 1.) * .12 * exp(-d * 2.2) * smoothstep(${(RO + 3.4).toFixed(1)}, ${(RO + 1.8).toFixed(1)}, vR), 1.); }` })); G.add(halo);
    const lamp = new THREE.PointLight(0xcfeaff, 9, 14, 2); lamp.position.set(0, 0, RO + 3); G.add(lamp);

    /* the replay: the week on the slider sets where price stands */
    const W = d.wire, wkName = (i) => { const t = W[i][0]; let y = 2021, a = 0, b = N - 1; for (let j = 0; j < d.years.length; j++) if (d.years[j][0] <= t) { y = d.years[j][1]; a = d.years[j][0]; b = (d.years[j + 1] || [a + 252])[0]; } if (y === 2021) { const m = 9.6 + (t / d.years[0][0]) * 2.4; return H.MON[Math.min(11, Math.floor(m))] + ' 2021'; } return H.MON[Math.min(11, Math.floor(12 * (t - a) / Math.max(250, b - a)))] + ' ' + y; };
    const priceAt = (t) => { if (t >= N - 1.5) return d.now; let i = Math.max(0, Math.min(W.length - 2, Math.floor((t - W[0][0]) / 5))); while (i > 0 && W[i][0] > t) i--; while (i < W.length - 2 && W[i + 1][0] <= t) i++; const u = H.clamp((t - W[i][0]) / (W[i + 1][0] - W[i][0]), 0, 1); return W[i][1] + (W[i + 1][1] - W[i][1]) * u; };
    let T = N - 1, goal = N - 1; ctx.scrub({ label: 'Watch it build', walk: true, n: W.length, value: W.length - 1, fmt: (i) => wkName(i) + ' · ' + H.int(W[i][1]), on: (i) => { goal = i >= W.length - 1 ? N - 1 : W[i][0]; if (still) { T = goal; ctx.redraw(); } } });

    /* labels stand at the right end of their ring, whichever way you look */
    const tags = [], picks = [], right = new THREE.Vector3(1, 0, 0), front = new THREE.Vector3(0, 0, 1), hgt = (px) => (px - d.now) * S;
    const nowT = { el: ctx.tag('<b>Now</b> <i>' + H.pts(d.now) + '</i>', '#EAFFFF', PHONE ? '' : 'r'), p: new THREE.Vector3(), y: 0, r: PHONE ? RO + 1.2 : -RO - 1.2 }; tags.push(nowT);
    const byN = [...L.slice(0, d.open.length)].sort((a, b) => a.o.days - b.o.days), up = byN.filter((l) => l.o.pts > 0), dn = byN.filter((l) => l.o.pts < 0), show = [up[3], dn[0], dn[2]];
    for (const l of byN) { const o = l.o, y = hgt(o.px);
      if (show.includes(l)) tags.push({ el: ctx.tag('<b>' + H.int(o.px) + '</b> <i>' + pct(o.p[1]) + '</i>', COL[l.k]), p: new THREE.Vector3(), y, r: RO + 0.1 });
      for (const f of [-1.15, -0.75, -0.36, 0, 0.36, 0.75, 1.15]) picks.push({ y, f, p: new THREE.Vector3(), kick: NAME[l.k] + ', untouched', title: H.pts(o.px), color: COL[l.k], rows: [['Made', day(o.d)], ['Away', pts(o) + ' (' + o.days.toFixed(1) + ' usual days)'], ['Next session', pct(o.p[0])], ['Within a week', pct(o.p[1])], ['Within a month', pct(o.p[2])]].concat(Math.abs(o.printed - o.px) > 1 ? [['Printed that day', H.pts(o.printed)]] : []), note: 'The odds are for any price this far away, this way, since 2021. The level adds nothing we could measure.' }); }

    const fresh = !still && !calm && firstOpen('magnets'), q = new THREE.Quaternion(), e3 = new THREE.Euler(), m4 = new THREE.Matrix4(), v3 = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1); let base = d.now, t2 = 0, sig = '';
    return { scene, camera, target: new THREE.Vector3(PHONE ? 2.3 : 2, -4.1 + poster(-3), 0), tags, picks, frame: { w: PHONE ? 8.4 : 9.5, h: PHONE ? 14.6 : 14 }, passes: [new Grade({ exposure: 1.15 })],
      update(t, dt, cam) {
        if (dt && T !== goal) { const g = goal - T; T = Math.abs(g) < 0.4 ? goal : T + g * (1 - Math.exp(-dt * 7)); }
        const today = T > N - 1.5; base = priceAt(T); U.uOff.value = (base / 190) % 1000; t2 += dt || 0;
        const c = cam || camera, az = Math.atan2(c.position.x, c.position.z); right.set(Math.cos(az), 0, -Math.sin(az)); front.set(Math.sin(az), 0, Math.cos(az)); U.uFace.value = -az;
        let n = 0; for (let i = 0; i < MAX; i++) { const l = L[i]; if (T < l.a || T > l.b + (T === goal ? 0 : 14)) continue; let y = (l.px - base) * S; if (y < BOT + 1.4 || y > TOP - 0.3) continue; const gone = T > l.b ? 1 - (T - l.b) / 14 : 1, near = l.b === 1e9;
          if (fresh && t < 1.15) { const u = H.clamp((t - 0.02 * n) / 0.8, 0, 1); y = TOP + (y - TOP) * (1 - Math.pow(1 - u, 3)); if (u <= 0) continue; }
          const bob = calm || still ? 0 : Math.sin(t2 * 0.9 + i * 1.7) * 0.018; e3.set((Math.sin(i * 12.9) * 0.006), 0, Math.cos(i * 7.3) * 0.006); q.setFromEuler(e3); v3.set(0, y + bob, 0); one.setScalar(0.6 + 0.4 * gone); rings.setMatrixAt(n, m4.compose(v3, q, one)); const cc = C[l.k]; aR.setXYZW(n, cc.r * cc.r, cc.g * cc.g, cc.b * cc.b, today && near ? l.p * (fresh ? H.smooth(0.5, 1.2, t) : 1) : 0); aS.setX(n, T > l.b ? 0.5 * gone * gone : 0); n++; }
        rings.count = n; rings.instanceMatrix.needsUpdate = aR.needsUpdate = aS.needsUpdate = true; const sg2 = n + ':' + Math.round(base); if (sg2 !== sig || t < 1.4) { sig = sg2; key.call(); }
        for (const g of tags) { g.p.copy(right).multiplyScalar(g.r).setY(g.y); g.hide = t < 1 || (g !== nowT && !today); } if (today !== nowT.td) { nowT.td = today; nowT.el.querySelector('b').textContent = today ? 'Now' : 'Price'; } const nt = H.pts(today ? d.now : Math.round(base)); if (nt !== nowT.s) { nowT.s = nt; nowT.el.querySelector('i').textContent = nt; nowT.w = null; }
        for (const p of picks) p.p.copy(front).multiplyScalar(Math.cos(p.f)).addScaledVector(right, Math.sin(p.f)).multiplyScalar(today ? RO : 1e4).setY(p.y);
      } };
  },
};
boot(hub);
