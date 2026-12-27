/* Engine room (wave 12-26, d-mega). The 15 biggest Nasdaq-100 companies as pistons in glass cylinders, over the plate they drive: NQ.
 * Piston area = the company's share of the index, stroke from its ring = its move that day, so the glowing swept volume IS the points it
 * pulled. The plate moves by NQ's own % on the same scale. Data: nq/hubs/engine.json (tools/hubs/engine_build.py). Nothing is typed in. */
import { boot, json, put, H, THREE } from './hubs.js?v=10';
import { GLSL, polish, lines, segs, filmed, labelsOn } from './filmkit.js?v=4';

const UP = new THREE.Color(0x4fc0ff), DN = new THREE.Color(0xff5a48), OFF = new THREE.Color(0x39424e);
const CX = 17, CZ = 17, TALL = 34, MID = 17, SC = 2.6, MAX = 14.5, PLATE = -17;      // SC: scene units per 1 % move, the same for pistons and plate
const sg = (x, d = 0) => { if (x == null) return 'no price'; const r = +(+x).toFixed(d); return (r > 0 ? '+' : r < 0 ? '−' : '') + H.pts(Math.abs(r), d); };
const day = (s) => ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][new Date(s + 'T12:00:00Z').getUTCDay()] + ' ' + H.md(s);

function rows(ul, list) {
  const max = Math.max(1, ...list.map((x) => (x.sum ? 0 : Math.abs(x.v || 0)))); ul.textContent = '';
  for (const x of list) {
    const li = document.createElement('li'), n = document.createElement('span'), b = document.createElement('span'), i = document.createElement('i'), v = document.createElement('b');
    li.className = (x.v == null || Math.abs(x.v) < .5 ? 'no' : x.v < 0 ? 'dn' : 'up') + (x.sum ? ' sum' : ''); b.className = 'en-bar'; b.setAttribute('aria-hidden', 'true');
    n.textContent = x.n; v.textContent = x.v == null ? x.why || 'no price' : sg(x.v); i.style.setProperty('--k', ((x.v || 0) / max).toFixed(3)); if (!x.sum) b.append(i); li.append(n, b, v); ul.append(li);
  }
}

const why = (c, r) => (c.t === 'WMT' ? 'no price' : c.in && r.d < c.in ? 'not in yet' : 'no price');
function showDay(d, i) {
  const r = d.days[i], got = r.p.reduce((a, x) => a + (x || 0), 0);
  put('big', sg(r.pts)); put('asof', 'NQ points · ' + day(r.d));
  put('listK', 'Who pulled NQ on ' + day(r.d) + ', in points');
  const l = d.cos.map((c, k) => ({ n: c.name, v: r.p[k], why: why(c, r) })).sort((a, b) => (b.v ?? -1e9) - (a.v ?? -1e9));
  rows(document.getElementById('enDay'), l.concat([{ n: 'All others', v: Math.round((r.pts - got) * 10) / 10, sum: true }, { n: 'NQ', v: r.pts, sum: true }]));
}

/* one stock's jump in NQ points, everything else standing still: share x move x NQ's last level */
function whatIf(d) {
  const co = document.getElementById('enCo'), pcEl = document.getElementById('enPc'), out = document.getElementById('enOut'), say = document.getElementById('enSay'); if (!co) return;
  const L = d.days[d.days.length - 1]; d.cos.forEach((c, i) => { const o = document.createElement('option'); o.value = i; o.textContent = c.name; co.append(o); }); co.value = String(d.lead[0][0]);
  const run = () => {
    const c = d.cos[+co.value], m = +pcEl.value, w = L.w[+co.value] ?? c.w, pts = w / 100 * m / 100 * L.nq, b = document.createElement('b'); out.textContent = sg(m) + '%'; pcEl.setAttribute('aria-valuetext', sg(m) + ' percent');
    b.textContent = 'about ' + sg(Math.round(pts)) + ' NQ points'; say.replaceChildren(c.name + ' ' + (m === 0 ? 'standing still' : (m > 0 ? 'up ' : 'down ') + Math.abs(m) + '%') + ' alone is ', b, ' (' + H.pts(w, 1) + '% of an index at ' + H.int(L.nq) + '). Big moves come together: of the ' + d.jump.n + ' times one of them moved 3% or more in these sessions, NQ went the same way and further ' + d.jump.more + ' times.');
  };
  co.addEventListener('change', run); pcEl.addEventListener('input', run); run();
}

const hub = {
  id: 'engine', still: 14, clear: 0x020304,
  bloom: { strength: 0.42, radius: 0.55, threshold: 0.55 },
  orbit: { yaw: 0.5, pitch: 0.5, dist: 190, minPitch: 0.12, maxPitch: 1.35, drift: 0.05 },
  data: () => json('../../nq/hubs/engine.json'),
  one: (d) => d.headline,
  text(d) {
    const n = d.days.length, b = d.breadth, f = d.fit, base = Math.round(b.base.up / b.base.n * 100), wt = Math.round(d.w15);
    showDay(d, n - 1);
    put('monthK', 'Last ' + d.month_n + ' sessions together, in points');
    rows(document.getElementById('enMonth'), d.month.filter((m) => m.n).map((m) => ({ n: d.cos[m.i].name, v: m.pts })));
    const l0 = d.lead[0];
    put('means', `NQ is not 100 equal companies: ${wt}% of it is these 15. ${d.cos[l0[0]].name} was the strongest single pull on ${l0[1]} of the last ${n} sessions, so its news matters most. `
      + `It is no forecast: after a rise carried by fewer than half of them, NQ was up the next day ${b.narrow.up} of ${b.narrow.n} times; after a broad rise ${b.broad.up} of ${b.broad.n}. Any day: ${b.base.up} of ${b.base.n} (${base}%). Both gaps are the size of luck.`);
    put('cannot', `Why a stock moved, or what comes next. The pulls are estimates: company prices come from a small round-the-clock market that follows the shares, and Walmart has no free price there. `
      + `On ${f.same} of the last ${f.n} sessions the pistons and NQ went the same way; the points were off by about ${f.err} a day, which includes the ${100 - wt}% of NQ not shown.`);
    put('source', d.source); whatIf(d);
  },
  build(ctx, d) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, 1, 900), N = d.cos.length, nD = d.days.length;
    const wmax = Math.max(...d.cos.map((c) => c.w)), tags = [], pist = [], lite = ctx.lite, SEG = lite ? 32 : 56;
    /* the biggest five in front, the smallest behind: nothing big hides something small */
    const spot = [[2, 0], [1, 0], [3, 0], [0, 0], [4, 0], [2, 1], [1, 1], [3, 1], [0, 1], [4, 1], [2, 2], [1, 2], [3, 2], [0, 2], [4, 2]];
    const cyl = new THREE.CylinderGeometry(1, 1, 1, SEG, 1, true), solid = new THREE.CylinderGeometry(1, 1, 1, SEG), rodG = new THREE.CylinderGeometry(1, 1, 1, 14);
    /* piston: a turned profile with two ring grooves and a rounded crown */
    const pr = [[0, -3], [.9, -3], [.97, -2.8], [.97, -.5], [.9, -.45], [.9, -.15], [.97, -.1], [.97, .3], [.9, .35], [.9, .65], [.97, .7], [.97, 1.5], [.93, 1.85], [.84, 2], [0, 2]].map((p) => new THREE.Vector2(p[0], p[1]));
    const pisG = new THREE.LatheGeometry(pr, SEG);
    const glassM = (r) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uR: { value: r }, uSel: { value: 0 } },
      vertexShader: 'varying vec3 vN; varying vec3 vV; varying float vY; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vY = position.y + .5; vN = normalize(vec3(position.x, 0., position.z)); vV = normalize(cameraPosition - w.xyz); gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: GLSL + `uniform float uSel; varying vec3 vN; varying vec3 vV; varying float vY; void main(){ vec3 n = normalize(vN); vec2 v = normalize(vV.xz); float f = 1. - abs(dot(n.xz, v)); float rim = pow(f, 5.) * .5 + pow(f, 18.) * .6;
        float s = smoothstep(.965, .985, dot(n, normalize(vec3(-.62, 0., .78)))) * .10; float lip = smoothstep(.985, 1., vY) + smoothstep(.02, .0, vY);
        float a = (rim * (.30 + .2 * vY) + s + lip * .16) * (1. + uSel); gl_FragColor = vec4(vec3(.62,.80,.95) * a, 1.); }` });
    /* the swept volume: light that thickens toward the piston */
    const gasM = () => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uC: { value: new THREE.Color() }, uK: { value: 0 }, uUp: { value: 1 } },
      vertexShader: 'varying float vY; varying vec3 vN; varying vec3 vV; void main(){ vY = position.y + .5; vec4 w = modelMatrix * vec4(position, 1.); vN = normalize(vec3(position.x, 0.0001, position.z)); vV = normalize(cameraPosition - w.xyz); gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: 'uniform vec3 uC; uniform float uK; uniform float uUp; varying float vY; varying vec3 vN; varying vec3 vV; void main(){ float t = uUp > 0. ? vY : 1. - vY; float c = abs(dot(normalize(vN.xz), normalize(vV.xz))); gl_FragColor = vec4(uC * uK * (.16 + .5 * t * t) * (.45 + .55 * c), 1.); }' });
    const cur = new Float32Array(N), tgt = new Float32Array(N), kOn = new Float32Array(N), kTo = new Float32Array(N); let plate = 0, plateT = 0;
    const ringSeg = (r, y, x, z, n = 48) => { const p = []; for (let i = 0; i < n; i++) p.push(x + Math.cos(i / n * 6.2832) * r, y, z + Math.sin(i / n * 6.2832) * r); return segs(p, true); };

    d.cos.forEach((c, i) => {
      const [gx, gz] = spot[i], x = (gx - 2) * CX, z = (1 - gz) * CZ, R = 7.4 * Math.sqrt(c.w / wmax);
      const g = new THREE.Group(); g.position.set(x, 0, z); scene.add(g);
      const glass = new THREE.Mesh(cyl, glassM(R)); glass.scale.set(R + .35, TALL, R + .35); glass.position.y = MID; glass.renderOrder = 5; g.add(glass);
      const pm = polish({ color: 0x5d6873, metal: 1, rough: .3, tint: 0x9fc4e6, emi: 0x000000, emiK: 0 }), p = new THREE.Mesh(pisG, pm); p.scale.set(R, 1.1, R); g.add(p);
      const gas = new THREE.Mesh(cyl, gasM()); gas.renderOrder = 4; g.add(gas);
      const crown = new THREE.Mesh(new THREE.CircleGeometry(1, SEG), new THREE.MeshBasicMaterial({ transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })); crown.rotation.x = -Math.PI / 2; crown.scale.setScalar(R * .8); g.add(crown);
      const rod = new THREE.Mesh(rodG, polish({ color: 0x7f8b98, metal: 1, rough: .3, tint: 0x9fc4e6 })); g.add(rod);
      const collar = new THREE.Mesh(solid, polish({ color: 0x3a434e, metal: 1, rough: .35, tint: 0x9fc4e6 })); collar.scale.set(R + 1.1, 1, R + 1.1); collar.position.y = -.5; g.add(collar);
      const rl = lines(ringSeg(R + .4, MID, x, z), new THREE.Color(0xdcecff), 1.3, { a: .5 }); rl.mesh.renderOrder = 6; scene.add(rl.mesh);
      const el = ctx.tag('<b>' + c.name + '</b> <i></i>', '#7FD4FF'), tg = { el, p: new THREE.Vector3(x, TALL + 2, z), key: false, hide: true, own: true }; tags.push(tg);
      pist.push({ c, g, glass, p, pm, gas, crown, rod, R, x, z, tg, num: el.querySelector('i') });
    });

    /* the plate they drive: NQ */
    const W2 = CX * 2 + 10, D2 = CZ + 10, shape = new THREE.Shape(), rr = 5;
    shape.moveTo(-W2 + rr, -D2); shape.lineTo(W2 - rr, -D2); shape.quadraticCurveTo(W2, -D2, W2, -D2 + rr); shape.lineTo(W2, D2 - rr); shape.quadraticCurveTo(W2, D2, W2 - rr, D2); shape.lineTo(-W2 + rr, D2); shape.quadraticCurveTo(-W2, D2, -W2, D2 - rr); shape.lineTo(-W2, -D2 + rr); shape.quadraticCurveTo(-W2, -D2, -W2 + rr, -D2);
    const plG = new THREE.ExtrudeGeometry(shape, { depth: 2.4, bevelEnabled: true, bevelSize: .5, bevelThickness: .5, bevelSegments: 3, curveSegments: 10 }); plG.rotateX(-Math.PI / 2);
    const plM = polish({ color: 0x222a33, metal: 1, rough: .28, tint: 0x8fb6da, emi: 0x4fc0ff, emiK: .0 }), pl = new THREE.Mesh(plG, plM); scene.add(pl);
    const outl = []; for (const v of shape.getPoints(10)) outl.push(v.x * 1.012, 1.2, -v.y * 1.02);
    const edge = lines(segs(outl, true), new THREE.Color(1, 1, 1), 2.4, { a: .9 }), edgeC = new THREE.Color(); scene.add(edge.mesh);
    const eA = edge.g.attributes.cA.data;
    const nqEl = ctx.tag('<b>NQ</b> <i></i>', '#F4F6F8'), nqT = { el: nqEl, p: new THREE.Vector3(0, 0, D2 + 2), key: true, own: true }; tags.push(nqT);
    /* where NQ started that day: a thin dashed outline the plate leaves */
    const zero = lines(segs(outl, true), new THREE.Color(0xbfd4e6), 1.1, { a: .28, dash: 3 }); zero.mesh.position.y = PLATE; scene.add(zero.mesh);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(150, 48), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uC: { value: new THREE.Color() } },
      vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: GLSL + 'uniform vec3 uC; varying vec2 vP; void main(){ float r = length(vP * vec2(.8, 1.2)); float a = exp(-r * r / 2600.); gl_FragColor = vec4(uC * a * .16 + (h21(gl_FragCoord.xy) - .5) / 255., a * .8); }' }));
    floor.rotation.x = -Math.PI / 2; floor.position.y = PLATE - 13; scene.add(floor);

    let at = -1, picked = null;
    const setDay = (i) => {
      i = H.clamp(i, 0, nD - 1); if (i === at) return; at = i; const r = d.days[i], best = r.p.map((v, k) => [Math.abs(v || 0), k]).sort((a, b) => b[0] - a[0]).slice(0, 3).map((x) => x[1]);
      pist.forEach((q, k) => {
        const m = r.m[k]; tgt[k] = m == null ? 0 : H.clamp(m * SC, -MAX, MAX); kTo[k] = m == null ? 0 : 1;
        q.num.textContent = r.p[k] == null ? why(q.c, r) : sg(r.p[k]); q.tg.key = best.includes(k); q.tg.w = null; q.el = null;
        q.tg.el.style.setProperty('--tag-c', m == null ? '#8B95A3' : m < 0 ? '#FF8A7A' : '#7FD4FF');
      });
      plateT = H.clamp(r.pct * SC, -11, 11); nqEl.querySelector('i').textContent = sg(r.pts) + ' (' + sg(r.pct, 1) + '%)'; nqT.w = null;
      nqEl.style.setProperty('--tag-c', r.pts < 0 ? '#FF8A7A' : '#7FD4FF');
      showDay(d, i);
    };
    const pose = (k) => {
      const q = pist[k], y = MID + cur[k], up = cur[k] >= 0, h = Math.max(.02, Math.abs(cur[k])), c = kOn[k] < .05 ? OFF : up ? UP : DN, a = Math.min(1, h / 2) * kOn[k];
      q.p.position.y = y - 2.2; q.gas.scale.set(q.R, h, q.R); q.gas.position.y = MID + cur[k] / 2; q.gas.material.uniforms.uC.value.copy(c); q.gas.material.uniforms.uK.value = a * 1.5; q.gas.material.uniforms.uUp.value = up ? 1 : -1; q.gas.visible = a > .01;
      q.crown.position.y = y + .06; q.crown.material.color.copy(c).multiplyScalar(.34 * a); q.pm.uniforms.uE.value.copy(c); q.pm.uniforms.uEK.value = .1 * a;
      const b0 = PLATE + plate + 2.4, t0 = y - 5, len = Math.max(.5, t0 - b0); q.rod.scale.set(Math.max(.7, q.R * .2), len, Math.max(.7, q.R * .2)); q.rod.position.y = b0 + len / 2;
      q.tg.p.y = TALL + 1.5; q.glass.material.uniforms.uSel.value = picked === k ? 1.6 : 0;
    };
    let held = false, all = false;
    const scr = ctx.scrub({ label: 'Day', walk: true, n: nD, value: nD - 1, fmt: (i) => day(d.days[i].d), on: (i) => { held = true; setDay(i); if (ctx.still || !ctx.redraw) { snap(); ctx.redraw && ctx.redraw(); } } });
    const snap = () => { cur.set(tgt); kOn.set(kTo); plate = plateT; };
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches || !!(window.OlyOnce && window.OlyOnce.instant), RUN = 10; setDay(ctx.still || calm ? nD - 1 : nD - RUN - 1); if (ctx.still || calm) snap();

    const picks = () => pist.map((q, k) => {
      const r = d.days[at];
      return { k, at: () => new THREE.Vector3(q.x, MID + cur[k], q.z), kick: day(r.d), title: q.c.name, color: r.p[k] == null ? '#8B95A3' : r.p[k] < 0 ? '#FF8A7A' : '#7FD4FF',
        rows: [['Pulled NQ', r.p[k] == null ? why(q.c, r) : sg(r.p[k]) + ' points'], ['Its own move', r.m[k] == null ? '—' : sg(r.m[k], 2) + '%'], ['Share of NQ', H.pts(r.w[k] ?? q.c.w, 1) + '%'], ['Last ' + d.month_n + ' sessions', (() => { const m = d.month.find((x) => x.i === k); return m && m.n ? sg(m.pts) + ' points' : '—'; })()]],
        note: q.c.t === 'WMT' ? 'No free price for this one, so its piston rests.' : q.c.in && r.d < q.c.in ? 'It joined the Nasdaq-100 on ' + H.md(q.c.in) + '.' : '' };
    });
    return filmed({
      scene, camera, target: new THREE.Vector3(0, 8, 0), tags, picks, onPick(it) { picked = it ? it.k : null; },
      update(t, dt) {
        if (!held && !ctx.still && !calm) { const i = Math.min(nD - 1, nD - RUN - 1 + Math.max(0, Math.floor((t - 1.2) / .55))); if (i !== at) { setDay(i); if (scr) scr.value(i); } }      // once on opening: the last ten sessions, then it rests on the newest
        const k = dt ? 1 - Math.exp(-dt * 9) : 1;
        for (let i = 0; i < N; i++) { cur[i] += (tgt[i] - cur[i]) * k; kOn[i] += (kTo[i] - kOn[i]) * k; }
        plate += (plateT - plate) * k; for (let i = 0; i < N; i++) pose(i);
        pl.position.y = PLATE + plate; edge.mesh.position.y = PLATE + plate; edgeC.copy(plate >= 0 ? UP : DN); const e = eA.array; if (e[0] !== edgeC.r) { for (let i = 0; i < e.length; i += 3) { e[i] = edgeC.r; e[i + 1] = edgeC.g; e[i + 2] = edgeC.b; } eA.needsUpdate = true; }
        floor.material.uniforms.uC.value.copy(edgeC); nqT.p.y = PLATE + plate - 2; nqT.hide = false;
        const more = labelsOn(); if (more !== all) { all = more; document.body.classList.toggle('en-all', more); for (const q of pist) { q.tg.el.querySelector('b').textContent = more ? q.c.t : q.c.name; q.tg.w = null; } }      // all 15 at once: the short names
        for (const q of pist) q.tg.hide = !(more || q.tg.key);
      },
    }, { redraw: ctx.redraw, dist: 190, hw: 54, hh: 44 });
  },
};
boot(hub);
