/* Data hub "The pull" (night-1228, newhubs). Five pools of black magnetic liquid that ARE the data (nq/hubs/metals.json,
 * tools/hubs/metals_build.py): oil, silver, gold, copper, natural gas. Real ferrofluid stands up in a honeycomb of spikes where a magnet pulls.
 * Here the magnet is the big funds: net long = spikes, taller = a stronger pull; net short = the liquid is pressed into a pit.
 * The rim light says how unusual that is for the market: white normal, blue crowded, red almost empty. The slider walks three years of weeks. */
import { boot, maybe, put, H, THREE } from './hubs.js?v=13';
import { studio, Grade, backdrop } from './film.js?v=1';
import { filmed } from './filmkit.js?v=7';
import { phone, sentence, rows, patch, day, sg } from './nh_kit.js?v=3';

const TAU = Math.PI * 2, TONE = { crowded: '#8FB8FF', normal: '#DFE7EE', empty: '#FF8A80' }, st = (r) => (r >= 90 ? 'crowded' : r <= 10 ? 'empty' : 'normal');
const WORD = { crowded: 'crowded', normal: 'normal', empty: 'almost empty' }, usd = (v) => '$' + (v >= 100 ? H.int(v) : v.toFixed(2));
const mon = (m) => H.MON[+m.slice(5) - 1] + ' ' + m.slice(0, 4);

const hub = {
  id: 'metals', still: 9, clear: 0x000000,
  bloom: { strength: 0.16, radius: 0.5, threshold: 1.0 },
  orbit: { yaw: innerWidth < 900 ? 0.1 : -0.24, pitch: innerWidth < 900 ? 0.72 : 0.5, dist: 22, minPitch: 0.12, maxPitch: 1.35, drift: 0.12 },
  async data() {
    const d = await maybe('../../nq/hubs/metals.json');
    if (!d || (d.markets || []).length !== 5 || !(d.weeks || []).length) throw new Error('no signal or no file yet. Open it again in a minute.');
    return { d };
  },
  text({ d }) {
    const M = Object.fromEntries(d.markets.map((m) => [m.id, m])), g = M.gold, o = M.oil;
    sentence(d.one);
    put('big', Math.abs(g.pull).toFixed(0) + '%'); put('bigK', 'of all gold contracts, net ' + (g.net >= 0 ? 'long' : 'short'));
    put('px', usd(g.price)); put('pxK', 'Gold ' + g.unit + ', ' + mon(g.month)); put('ox', usd(o.price)); put('oxK', 'Oil ' + o.unit + ', ' + mon(o.month));
    put('ct', H.int(Math.abs(g.net))); put('ctK', 'Gold contracts, net ' + (g.net >= 0 ? 'long' : 'short'));
    rows('now', d.markets.slice().sort((a, b) => b.pull - a.pull).map((m) => [m.name, usd(m.price) + ' ' + m.unit + ', ' + sg(m.year, 0) + ' in a year · ' + WORD[m.state] + ' for this market', sg(m.pull, 1), m.state === 'crowded' ? 'good' : m.state === 'empty' ? 'bad' : '', Math.abs(m.pull) / d.top]));
    const L = [], one = (m, k, w) => { const q = m.after[k], b = m.after.base; if (q && q.avg != null) L.push([m.name + ' ' + w, 'up ' + q.up + ' of 100 months, normally ' + b.up + ' · ' + q.n + ' cases · ' + (q.real ? 'beats luck' : 'luck'), sg(q.avg, 1), q.real ? 'good' : 'dim']); };
    for (const m of d.markets) { one(m, 'crowded', 'crowded'); one(m, 'empty', 'almost empty'); } rows('after', L);
    const n = L.length, real = L.filter((r) => r[3] === 'good').length;
    put('means', real ? real + ' of ' + n + ' looks beat luck. That is a lead to watch on paper, not a trade yet.' : 'Do not buy or sell gold or oil because the funds are in or out. We checked ' + n + ' ways of doing that since ' + g.after.from.slice(0, 4) + ' and none beat luck. Use this to know who is in the room before a big report, nothing more.');
    put('src', 'Source: ' + d.source + '. Positions of ' + day(d.asof) + ', prices to ' + mon(d.prices_to) + '. Crowded = the strongest tenth of the last three years, almost empty = the weakest tenth. What followed = the price change from the first to the second month after.');
  },
  build(ctx, { d }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, 0.1, 400), lite = ctx.lite, NW = d.weeks.length, P = phone();
    backdrop(scene, 0x05080c, 0x000000);
    scene.environment = studio(ctx.renderer, { keyK: 10, rim: 0xdfeaff, rimK: 26, fill: 0x9db4cc, fillK: 3.4, room: 0x040506 });
    const sun = new THREE.DirectionalLight(0xffffff, 0.5); sun.position.set(-5, 9, 4); scene.add(sun);
    /* gold in the middle, big; the other four round it so no pool hides another */
    const seat = P ? { gold: [0, 0.05, 1.5], oil: [-1.85, -2.6, 1.16], silver: [1.85, -2.6, 1.16], copper: [-1.85, 2.75, 1.16], gas: [1.85, 2.75, 1.16] }
      : { gold: [0, 0, 1.55], oil: [-3.35, -1.35, 1.25], silver: [3.35, -1.35, 1.25], copper: [-3.0, 1.75, 1.25], gas: [3.0, 1.75, 1.25] };
    const HEX = `vec2 hexc(vec2 p){ const vec2 s = vec2(1., 1.7320508); vec4 c = floor(vec4(p, p - vec2(.5, 1.)) / s.xyxy) + .5; vec4 h = vec4(p - c.xy * s, p - (c.zw + .5) * s); return dot(h.xy, h.xy) < dot(h.zw, h.zw) ? h.xy : h.zw; }
      uniform float uPull; uniform float uT; uniform float uR;
      float fluid(vec2 p){ float r = length(p) / uR, up = max(uPull, 0.), dn = max(-uPull, 0.);
        float env = pow(max(0., 1. - r * r * 1.12), 1.35); float k = 3.05; vec2 q = hexc(p * k + vec2(.0, .0)); float d = sqrt(dot(q, q) * 4. + .004);
        float cone = exp(-d * 2.5) * 1.08 + .2 * exp(-d * d * 1.5); float gate = smoothstep(.015, .13, up);
        float swell = env * up * .62; float spikes = cone * env * gate * (.16 + 1.62 * up) * (1. + .035 * sin(uT * 1.7 + p.x * 5. + p.y * 3.));
        float pit = -dn * 1.25 * exp(-r * r * 5.5) + dn * .34 * exp(-pow((r - .74) * 6., 2.)); float rip = dn * .05 * cos(r * 34. - uT * 1.6) * smoothstep(.95, .3, r) * smoothstep(.0, .12, r);
        float skin = .008 * sin(p.x * 6. + uT) * sin(p.y * 7. - uT * .8) * (1. - r); float men = .11 * smoothstep(.86, 1., r); return swell + spikes + pit + rip + skin + men; }`;
    const pools = d.markets.map((m, i) => {
      const [x, z, R] = seat[m.id], g = new THREE.Group(); g.position.set(x, 0, z); scene.add(g);
      const U = { uPull: { value: 0 }, uT: { value: 0 }, uR: { value: R }, uTone: { value: new THREE.Color(1, 1, 1) }, uDim: { value: 1 } };
      /* the liquid: a polar net, fine where the spikes are; the normal is worked out for every pixel from the same height, so the tips stay sharp */
      const na = lite ? 120 : P ? 200 : 260, nr = lite ? 48 : P ? 84 : 110, V = [0, 0, 0], I = [];
      for (let a = 1; a <= nr; a++) for (let b = 0; b < na; b++) { const r = a / nr * R, t = b / na * TAU; V.push(Math.cos(t) * r, 0, Math.sin(t) * r); }
      for (let b = 0; b < na; b++) I.push(0, 1 + (b + 1) % na, 1 + b);
      for (let a = 0; a < nr - 1; a++) for (let b = 0; b < na; b++) { const p = 1 + a * na + b, q = 1 + a * na + (b + 1) % na; I.push(p, q, p + na, q, q + na, p + na); }
      const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(V, 3)); geo.setAttribute('normal', new THREE.Float32BufferAttribute(V.map((_, k) => (k % 3 === 1 ? 1 : 0)), 3)); geo.setIndex(I);
      const liquid = new THREE.Mesh(geo, patch(new THREE.MeshStandardMaterial({ color: 0x13171c, metalness: 0.92, roughness: 0.13, envMapIntensity: 2.7 }), { key: 'mt-liq', uniforms: U,
        vdecl: 'varying vec2 vP; varying float vHt;' + HEX, vert: 'vP = position.xz; vHt = fluid(vP); transformed.y += vHt;', fdecl: 'varying vec2 vP; varying float vHt; uniform vec3 uTone; uniform float uDim;' + HEX,
        normal: 'float e = .006; vec3 nl = normalize(vec3(fluid(vP - vec2(e, 0.)) - fluid(vP + vec2(e, 0.)), 2. * e, fluid(vP - vec2(0., e)) - fluid(vP + vec2(0., e)))); normal = normalize((viewMatrix * vec4(nl, 0.)).xyz);',
        glow: 'float ed = length(vP) / uR; totalEmissiveRadiance += uTone * uDim * (.55 * pow(ed, 14.) + .05 * pow(1. - abs(normal.z), 3.) * smoothstep(.3, 1., ed)) + vec3(.0);' }));
      liquid.frustumCulled = false; g.add(liquid);
      /* the dish: a turned black-steel cup with a thin line of light under the lip */
      const cup = new THREE.Mesh(new THREE.LatheGeometry([[R, 0.06], [R + 0.015, 0.15], [R + 0.05, 0.17], [R + 0.13, 0.15], [R + 0.15, 0.1], [R + 0.13, -0.26], [R + 0.2, -0.3], [R + 0.2, -0.36], [R, -0.36]].map((p) => new THREE.Vector2(p[0], p[1])), lite ? 72 : 144), new THREE.MeshStandardMaterial({ color: 0x2c3238, metalness: 1, roughness: 0.22, side: THREE.DoubleSide })); g.add(cup);
      const lampM = new THREE.MeshBasicMaterial({ color: 0xffffff }), lamp = new THREE.Mesh(new THREE.TorusGeometry(R + 0.155, 0.011, 8, lite ? 80 : 160), lampM); lamp.rotation.x = Math.PI / 2; lamp.position.y = -0.31; g.add(lamp);
      const poolM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTone: U.uTone, uDim: U.uDim, uR: { value: R } }, vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
        fragmentShader: 'varying vec2 vP; uniform vec3 uTone; uniform float uDim; uniform float uR; void main(){ float r = length(vP) - uR - .16; gl_FragColor = vec4(uTone * uDim * .16 * exp(-max(r, 0.) * 4.5) * step(0., r) * (1. - smoothstep(.8, 1.2, r)), 1.); }' });
      const halo = new THREE.Mesh(new THREE.CircleGeometry(R + 1.4, 64), poolM); halo.rotation.x = -Math.PI / 2; halo.position.y = -0.36; g.add(halo);
      const t = ctx.tag('<b></b><i></i>', TONE.normal, ''); t.querySelector('b').textContent = m.name;
      return { m, i, g, U, x, z, R, lampM, now: 0, tag: { el: t, i: t.querySelector('i'), key: true, p: new THREE.Vector3() } };
    });
    const floor = new THREE.Mesh(new THREE.CircleGeometry(30, 64), new THREE.MeshStandardMaterial({ color: 0x020203, metalness: 0.6, roughness: 0.5, envMapIntensity: 0.25 })); floor.rotation.x = -Math.PI / 2; floor.position.y = -0.38; scene.add(floor);

    let wk = NW - 1, sel = -1; const C = new THREE.Color();
    const pull = (q) => q.m.pulls[wk] / d.top, rank = (q) => q.m.ranks[wk], high = (q) => (q.now >= 0 ? 0.5 + q.now * 1.9 : 0.42);
    const detail = (q) => { const v = q.m.pulls[wk], s = st(rank(q)), last = wk === NW - 1;
      return { i: q.i, at: () => new THREE.Vector3(q.x, high(q) * 0.45, q.z), kick: 'Week of ' + day(d.weeks[wk]), title: q.m.name, color: TONE[s],
        rows: [['Funds are net', v >= 0 ? 'long' : 'short'], ['Pull', Math.abs(v).toFixed(1) + '% of all contracts'], ['Stronger than', rank(q) + ' of 100 weeks']].concat(last ? [['Long', H.int(q.m.long) + ' contracts'], ['Short', H.int(q.m.short) + ' contracts'], ['One contract', q.m.size]] : []),
        note: s === 'normal' ? 'Nothing unusual for this market.' : s === 'crowded' ? 'Crowded for this market. That alone has not said what comes next.' : 'Almost empty for this market. That alone has not said what comes next.' }; };
    const label = (q) => { const v = q.m.pulls[wk], c = TONE[st(rank(q))], x = ' ' + sg(v, 0); if (q.lx !== x + c) { q.lx = x + c; q.tag.i.textContent = x; q.tag.el.style.setProperty('--tag-c', c); q.tag.w = null; } };
    ctx.scrub({ walk: true, label: 'Week', n: NW, value: NW - 1, fmt: (k) => day(d.weeks[k]), on: (k) => { wk = k; if (ctx.redraw) ctx.redraw(); } });
    return filmed({
      scene, camera, target: new THREE.Vector3(0, 0.35, 0.1), tags: pools.map((q) => q.tag), passes: [new Grade({ exposure: 1.2, vignette: 0.3 })], frame: P ? { w: 4.0, h: 3.9 } : { w: 5.3, h: 3.5 },
      picks: () => pools.flatMap((q) => { const a = detail(q); return [[0, 0], [0.55, 0], [-0.55, 0], [0, 0.55], [0, -0.55]].map(([u, v]) => ({ ...a, at: () => new THREE.Vector3(q.x + u * q.R, u || v ? 0.15 : high(q) * 0.45, q.z + v * q.R) })); }),
      onPick: (it) => { sel = it ? it.i : -1; },
      update(t, dt) {
        const e = dt ? 1 - Math.exp(-dt * 5) : 1;
        for (const q of pools) { const rise = H.ease((t - 0.2 - q.i * 0.12) / 1.8), s = st(rank(q)); q.now += (pull(q) - q.now) * e; q.U.uPull.value = q.now * rise; q.U.uT.value = ctx.still ? 0 : t;
          C.set(s === 'crowded' ? 0x2f6bff : s === 'empty' ? 0xff1a0c : 0xb9c6d2); q.U.uTone.value.lerp(C, e); q.U.uDim.value += ((sel < 0 || sel === q.i ? 1 : 0.2) - q.U.uDim.value) * e; q.lampM.color.copy(q.U.uTone.value).multiplyScalar(2.2 * q.U.uDim.value);
          label(q); q.tag.p.set(q.x - 0.2, high(q) + 0.35, q.z); q.tag.hide = t < 1.6; }
      },
    }, { redraw: ctx.redraw });
  },
};
boot(hub);
