/* Data hub "Racks and wires" (night-1226, lane d-chips). A hall of server racks that IS the data (nq/hubs/power.json, tools/hubs/power_build.py):
 * one rack per half year since 2014, as tall as the money going into building US data centres (each server = 2.5 billion dollars a year), and
 * behind them a power line on pylons, as high as the electricity the US makes (index, 2014 = the first pylon). The racks climb past a line that
 * hardly moves. The slider builds the hall half year by half year. US statistics only, never an account. */
import { boot, maybe, put, H, THREE } from './hubs.js?v=12';
import { studio, Grade, backdrop, mirror } from './film.js?v=1';
import { filmed, lines } from './filmkit.js?v=6';

const UNIT = 2.5, UH = 0.155, W = 11, WIRE0 = 3.1, DOC = document;
const MON = H.MON, mon = (m) => MON[+m.slice(5) - 1] + ' ' + m.slice(0, 4), qn = (q) => q.slice(5) + ' ' + q.slice(0, 4), day = (s) => H.md(s) + ' ' + s.slice(0, 4);
const n1 = (v) => (v >= 10 ? H.int(v) : H.pts(v, 1)), $b = (v) => '$' + n1(v) + 'B', sg = (v) => (v >= 0 ? '+' : '−') + H.pts(Math.abs(v), 1) + '%';

const hub = {
  id: 'power', still: 9, clear: 0x000000,
  bloom: { strength: 0.45, radius: 0.5, threshold: 0.85 },
  orbit: { yaw: innerWidth < 900 ? 0.7 : 0.5, pitch: innerWidth < 900 ? 0.27 : 0.2, dist: 26, minPitch: 0.04, maxPitch: 1.2, drift: 0.1 },
  oneK: 'Now',
  one({ d }) {
    const x = d.dc.now / d.dc.ago;
    return 'The US is putting ' + n1(d.dc.now) + ' billion dollars a year into data centres, ' + (x > 1.9 ? 'about ' + H.pts(x, 1).replace('.0', '') + ' times' : (x >= 1 ? 'up ' : 'down ') + H.int(Math.abs(x - 1) * 100) + '% on') +
      ' a year ago. The electricity it makes is ' + (d.wires.yoy >= 0 ? 'up ' : 'down ') + H.pts(Math.abs(d.wires.yoy), 1) + '%.';
  },
  async data() {
    const d = await maybe('../../nq/hubs/power.json');
    if (!d || !d.racks || d.racks.length < 6 || !d.dc) throw new Error('no signal or no file yet. Open it again in a minute.');
    return { d };
  },
  text({ d }) {
    const n = d.nq, f = (t) => t.up + ' of ' + t.n, b = d.buyers;
    put('big', $b(d.dc.now)); put('bigK', 'a year, ' + mon(d.month));
    put('wires', sg(d.wires.yoy)); put('wiresK', 'Electricity made, in a year (' + sg(d.wires.since) + ' since ' + d.wires.from + ')');
    put('grid', $b(d.power.now)); put('gridK', 'A year into power plants and lines (' + $b(d.power.ago) + ' a year ago)');
    put('price', d.price ? H.pts(d.price.now * 100, 1) + '¢' : 'Not connected'); put('priceK', d.price ? 'Home price per kWh, ' + mon(d.price.month) : 'Home price per kWh: needs a free BLS reading');
    put('nq', 'The four biggest buyers are four of the biggest names in the Nasdaq 100, and their spending is what the chip companies sell. When the data centre figure rose, NQ was up ' + f(n.rose) +
      ' times over the next month; when it fell, ' + f(n.fell) + '. Any month since ' + n.from.slice(0, 4) + ': ' + H.int(n.base.up / n.base.n * 100) + ' in 100. No edge there: use it as background.');
    put('src', 'Sources: US Census Bureau (construction, ' + mon(d.month) + ', first figures), Federal Reserve G.17 (electricity output, ' + mon(d.wires.month) + '), company filings (' + qn(b.q) + ')' + (d.price ? ', US Bureau of Labor Statistics (price)' : '') + '. Read ' + day(d.asof) + '.');
    const box = DOC.querySelector('[data-k="list"]'), m = Math.max(...b.firms.map((x) => x.now));
    b.firms.slice().sort((x, y) => y.now - x.now).forEach((x) => {
      const r = DOC.createElement('div'); r.className = 'dc-r'; r.innerHTML = '<span></span><span></span><i></i>';
      r.children[0].textContent = x.name + ' '; const em = DOC.createElement('em'); em.textContent = $b(x.ago) + ' a year ago'; r.children[0].append(em);
      r.children[1].textContent = $b(x.now); r.children[2].style.setProperty('--w', (x.now / m * 100).toFixed(1) + '%'); box.append(r);
    });
  },
  build(ctx, { d }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(34, 1, 0.1, 400);
    backdrop(scene, 0x000000, 0x010302);
    scene.environment = studio(ctx.renderer, { keyK: 5, rim: 0xd8fff0, rimK: 8, fill: 0x3f8f78, fillK: 0.8, room: 0x040807 });
    const sun = new THREE.DirectionalLight(0xffffff, 1); sun.position.set(-4, 9, 7); scene.add(sun);
    const R = d.racks, n = R.length, X = (i) => -W / 2 + (i + 0.5) / n * W, hOf = (v) => v / UNIT * UH, bw = W / n * 0.74, bd = 0.78;
    const world = new THREE.Group(); scene.add(world);
    const box = new THREE.BoxGeometry(1, 1, 1); box.translate(0, 0.5, 0);
    const racks = R.map((r, i) => {
      const u = { uH: { value: hOf(r.dc) }, uNew: { value: i === n - 1 ? 1 : 0 }, uP: { value: 0 }, uId: { value: i }, uT: { value: 0 } };
      const m = new THREE.MeshStandardMaterial({ color: 0x20272b, roughness: 0.34, metalness: 0.8 });
      m.onBeforeCompile = (s) => {
        Object.assign(s.uniforms, u);
        s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO; varying vec3 vNo;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvO = position; vNo = normal;');
        s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
          varying vec3 vO; varying vec3 vNo; uniform float uH; uniform float uNew; uniform float uP; uniform float uId; uniform float uT;
          float h1(vec2 p){ vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }`)
          .replace('#include <emissivemap_fragment>', `
            float yy = vO.y * uH / ${UH.toFixed(3)}, cell = floor(yy), fy = fract(yy); float front = step(0.5, vNo.z), side = step(0.5, abs(vNo.x));
            float aa = clamp(fwidth(yy) * 1.2, 0.02, 0.5); float seam = smoothstep(0.10 - aa * 0.5, 0.10 + aa * 0.5, fy) * smoothstep(0.04, 0.04 + aa, 1.0 - fy);
            diffuseColor.rgb *= mix(0.35, 1.0, seam * max(front, 0.0) + (1.0 - front));
            vec3 on = mix(vec3(0.03, 0.62, 0.34), vec3(0.22, 1.0, 0.62), uNew * 0.8 + uP);
            float cx = (vO.x + 0.5) * 5.0, ci = floor(cx); float led = step(0.24, fract(cx)) * step(fract(cx), 0.78) * step(0.34, fy) * step(fy, 0.72);
            float live = step(0.34, h1(vec2(ci + uId * 7.0, cell))) * (0.55 + 0.45 * sin(uT * (0.5 + h1(vec2(cell, ci)) * 0.9) + h1(vec2(ci, cell + uId)) * 6.28));
            float far = smoothstep(0.55, 0.2, fwidth(yy)); vec3 lit = on * mix(0.22, led * live * 1.5, far);
            totalEmissiveRadiance += front * lit * (0.5 + 0.8 * uNew + uP) + on * step(0.5, vNo.y) * (0.35 + 0.6 * uNew + uP) + side * on * 0.05 * seam;`);
      };
      m.customProgramCacheKey = () => 'dc-rack';
      const q = new THREE.Mesh(box, m); q.position.set(X(i), 0, 0); q.scale.set(bw, hOf(r.dc), bd); q.u = u; world.add(q); return q;
    });
    const mir = mirror(scene, world, { y: -0.01, keep: 0.82, fade: 12, lift: 0, color: 0x030605, glow: 0x000302 });

    /* the power line: five pylons, the wire hangs between them; its height at every half year is the electricity made (2014 = WIRE0) */
    const wy = (i) => WIRE0 * (1 + (R[i].wires ?? R[i - 1].wires) / 100), zW = -2.0, pyl = [0, 6, 12, 18, n - 1], seg = [], add = (a, b) => seg.push(...a, ...b);
    for (const i of pyl) {
      const x = X(i), y = wy(i) + 0.32, w0 = 0.42, w1 = 0.1, L = 6, c = (k, sx, sz) => { const w = H.lerp(w0, w1, k / L); return [x + sx * w, y * k / L, zW + sz * w]; };
      for (let k = 0; k < L; k++) for (const [a, b] of [[[-1, 1], [1, 1]], [[1, 1], [1, -1]], [[1, -1], [-1, -1]], [[-1, -1], [-1, 1]]]) { add(c(k, ...a), c(k + 1, ...a)); add(c(k, ...a), c(k + 1, ...b)); add(c(k + 1, ...a), c(k + 1, ...b)); }
      for (const s of [-1, 1]) { add([x, y, zW], [x, y - 0.02, zW + s * 0.95]); add([x, y - 0.34, zW], [x, y - 0.02, zW + s * 0.95]); add([x, y - 0.02, zW + s * 0.95], [x, wy(i), zW + s * 0.95]); }
    }
    const steel = lines(new Float32Array(seg), new THREE.Color(0x27323a), 1.1, { solid: true, a: 0 }); steel.mesh.renderOrder = 2; scene.add(steel.mesh);
    const wire = (z) => { const p = []; for (let j = 0; j < pyl.length - 1; j++) { const a = pyl[j], b = pyl[j + 1];
      for (let k = 0; k <= 24; k++) { const f = k / 24; p.push(new THREE.Vector3(H.lerp(X(a), X(b), f), H.lerp(wy(a), wy(b), f) - Math.sin(Math.PI * f) * 0.16, z)); } } return p; };
    const wires = [], wm = new THREE.ShaderMaterial({ uniforms: { uT: { value: 0 }, uA: { value: 0 } }, transparent: true,
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform float uT; uniform float uA; varying vec2 vUv; void main(){ float p = fract(vUv.x * 4.0 - uT * 0.16); float g = exp(-pow((p - 0.5) * 16.0, 2.0)); gl_FragColor = vec4(mix(vec3(0.30, 0.62, 0.85), vec3(1.0, 1.5, 1.9), g), uA * step(vUv.x, uA)); }' });
    for (const s of [-1, 1]) { const t = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(wire(zW + s * 0.95)), ctx.lite ? 120 : 260, 0.022, 6, false), wm); t.renderOrder = 3; scene.add(t); wires.push(t); }

    let cur = n - 1, sel = -1;
    const head = (i) => new THREE.Vector3(X(i), hOf(R[i].dc) + 0.14, 0);
    const tags = [
      { el: ctx.tag('<b>Data centres</b> <i>' + $b(R[n - 1].dc) + '</i>', '#4FE3A5', 'r'), p: head(n - 1), key: true, now: true },
      { el: ctx.tag('<b>Electricity made</b> <i>' + sg(d.wires.since) + ' since ' + d.wires.from + '</i>', '#BFE4FF', ''), p: new THREE.Vector3(X(0), wy(0) + 0.95, zW), key: true },
      ...[0, 8, 16, 20].map((i) => ({ el: ctx.tag('<i>' + R[i].k.slice(0, 4) + '</i>', '#9FB8B0', ''), p: new THREE.Vector3(X(i), hOf(R[i].dc) + 0.2, 0), key: false })),
    ];
    const pick = (i) => ({ i, p: head(i), kick: 'Half year', title: R[i].months, color: '#4FE3A5',
      rows: [['Data centres', n1(R[i].dc) + ' billion dollars a year'], ['Power supply', n1(R[i].power) + ' billion dollars a year'], ['Electricity made', R[i].wires == null ? '—' : sg(R[i].wires) + ' against ' + d.wires.from]],
      note: R[i].n < 6 ? 'Only ' + R[i].n + ' of 6 months are out so far.' : i > 1 ? 'Data centre money was ' + n1(R[i - 2].dc) + ' billion a year before.' : '' });
    const sc = ctx.scrub({ walk: true, label: 'Half year', n, value: n - 1, fmt: (k) => R[k].months.replace(/^(\w+) to /, '$1 to ') + ' · ' + $b(R[k].dc),
      on: (k) => { cur = k; tags[0].p.copy(head(k)); tags[0].el.querySelector('i').textContent = $b(R[k].dc); tags[0].w = null; if (ctx.redraw) ctx.redraw(); } });
    return filmed({
      scene, camera, target: new THREE.Vector3(0.2, innerWidth < 900 ? 2.5 : 2.9, -0.6), tags, picks: () => R.map((r, i) => pick(i)).slice(0, cur + 1), passes: [new Grade({ exposure: 1.15 })], frame: innerWidth < 900 ? { w: 4.9, h: 4.8 } : { w: 6.4, h: 4.4 },
      onPick: (it) => { sel = it ? it.i : -1; },
      update(t, dt) {
        const e = dt ? 1 - Math.exp(-dt * 11) : 1;
        racks.forEach((m, i) => {
          const up = H.ease((t - 0.3 - i / n * 1.3) / 0.8), on = i <= cur ? 1 : 0; m.k = (m.k ?? 1) + (on - (m.k ?? 1)) * e;
          const h = hOf(R[i].dc) * up * m.k; m.scale.y = Math.max(0.002, h); m.u.uH.value = Math.max(0.002, h); m.u.uT.value = t;
          m.u.uP.value += ((sel === i ? 1 : 0) - m.u.uP.value) * e; m.u.uNew.value += ((i === cur ? 1 : 0) - m.u.uNew.value) * e;
        });
        mir.sync(); steel.opacity = 0.75 * H.smooth(0, 0.9, t); wm.uniforms.uT.value = t; wm.uniforms.uA.value = H.smooth(0.5, 2.2, t);
        for (const g of tags) g.hide = t < 2;
      },
    }, { redraw: ctx.redraw });
  },
};
boot(hub);
