/* Data hub "Money soon" (night-1228, newhubs). Straps of notes on three black steps that ARE the data (nq/hubs/cash.json, tools/hubs/cash_build.py):
 * the front step = first money within 7 days, the middle one within 30, the back one within 60. One strap = 100 dollars likely by day 60.
 * The solid straps are the dollars weighed by the chance; the empty frames above them are the part that may not come. The slider walks the days:
 * a pile lands on the day its first money would. Public offers only, never an account of his. */
import { boot, maybe, put, H, THREE } from './hubs.js?v=12';
import { studio, Grade, backdrop } from './film.js?v=1';
import { filmed, lines } from './filmkit.js?v=6';
import { phone, sentence, box, el, links, print, patch, day, FONT } from './nh_kit.js?v=2';

const $ = (v) => '$' + H.int(v), W = 0.66, D = 1.52, T = 0.2, ACC = '#7DF0C2', DOC = document;
const today = () => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
const byDay = (r, d) => (d < r.days ? 0 : d <= 30 ? r.d30 : r.d30 + (r.d60 - r.d30) * (Math.min(d, 60) - 30) / 30);
const left = (r) => Math.round((Date.parse(r.ends + 'T12:00Z') - Date.parse(today() + 'T12:00Z')) / 864e5);
const ends = (r) => { if (!r.ends) return ''; const n = left(r); return n === 0 ? 'ends today' : n === 1 ? 'ends tomorrow' : n < 10 ? 'ends in ' + n + ' days' : 'ends ' + H.md(r.ends); };
const lower = (s) => s[0].toLowerCase() + s.slice(1);

const hub = {
  id: 'cash', still: 9, clear: 0x000000,
  bloom: { strength: 0.18, radius: 0.5, threshold: 1.0 },
  orbit: { yaw: 0.44, pitch: 0.44, dist: 24, minPitch: 0.1, maxPitch: 1.35, drift: 0.12 },
  async data() {
    const d = await maybe('../../nq/hubs/cash.json');
    if (!d || !Array.isArray(d.rows)) throw new Error('no signal or no file yet. Open it again in a minute.');
    d.rows = d.rows.filter((r) => !r.ends || r.ends >= today());                 // an offer that ended since the last build is gone here too
    if (!d.rows.length) throw new Error('every offer on file has ended');
    d.top = d.rows.find((r) => r.id === d.best) || d.rows.find((r) => r.d30) || d.rows[0];
    return { d };
  },
  text({ d }) {
    const b = d.top, age = Math.round((Date.parse(today()) - Date.parse(d.asof)) / 864e5);
    sentence(b.name + '. First money in about ' + b.days + ' days, ' + b.chance + ' in 100 that it works. Start: ' + lower(b.steps[0]).replace(/\s*\(.*?\)/g, '').split(',')[0].replace(/\.$/, '') + '.');
    put('big', $(b.d30)); put('bigK', 'in 30 days, about ' + b.hours + ' hours of work');
    put('days', b.days + ' days'); put('daysK', 'To the first money, best one'); put('odds', b.chance + ' in 100'); put('oddsK', 'It works, best one');
    const soon = d.rows.filter((r) => r.ends).sort((x, y) => (x.ends < y.ends ? -1 : 1))[0]; put('end', soon ? H.md(soon.ends) : 'None'); box('end').classList.toggle('nh-warn', !!soon && left(soon) <= 7); put('endK', soon ? 'Next to end: ' + soon.short : 'Nothing ends soon');
    const host = box('list'); host.textContent = '';
    d.rows.forEach((r, i) => {
      const x = el('details', 'cs-d'), s = el('summary', 'nh-r'), l = el('span', '', r.name), late = r.days > 60;
      l.append(el('small', '', (late ? 'first money after ' + r.days + ' days' : 'first money about day ' + r.days) + ' · ' + r.chance + ' in 100')); const flag = [r.d30 && !late ? $(r.d30) + ' by day 30' : '', r.pay ? 'needs a real paycheck' : '', r.either.length ? 'one of the two, not both' : '', r.ends ? ends(r) : ''].filter(Boolean).join(' · '); if (flag) l.append(el('small', r.ends && left(r) <= 7 ? 'nh-warn' : '', flag));
      s.append(l, el('b', '', late ? 'later' : $(r.d60))); if (i === 0) x.classList.add('is-top'); x.append(s);
      const ol = el('ol', 'cs-o'); r.steps.forEach((t) => ol.append(el('li', '', t))); x.append(ol, el('p', 'nh-p', 'Watch out: ' + r.risk));
      if (r.up) x.append(el('p', 'nh-p', 'You put in ' + $(r.up) + (r.either.length ? ': locked until March, stays yours' + (r.id === 'coinbase-100' ? ', and it needs one crypto buy.' : '.') : ' first.'))); if (r.tax) x.append(el('p', 'nh-p', 'Tax: ' + r.tax)); const n = el('p', 'cs-l'); links(n, r.links); for (const t of r.also || []) n.append(el('span', 'nh-also', t)); x.append(n); host.append(x);
    });
    put('means', 'Selling your things is the quickest money. Answering TurboTax questions is the steady one: the work is there until April 15. Most bank offers need a real paycheck sent to them. This is a list to pick from: some offers rule each other out and all of them take hours, so do not add them up.');
    put('src', d.source + '. Pages read ' + day(d.asof) + (age > 14 ? ': that is ' + age + ' days ago, so check each page before you act' : '') + '. Dollars on the right are by day 60.');
  },
  build(ctx, { d }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(28, 1, 0.1, 400), lite = ctx.lite, P = phone();
    backdrop(scene, 0x030605, 0x000000);
    scene.environment = studio(ctx.renderer, { keyK: 7, rim: 0xd9fff0, rimK: 9, fill: 0x7fb8a2, fillK: 1.1, room: 0x040605 });
    const sun = new THREE.DirectionalLight(0xffffff, 2.3); sun.position.set(-7, 6, 3.4); scene.add(sun);
    const R = d.rows.filter((r) => r.days <= 60 && r.d60 > 0), zone = (r) => (r.days <= 7 ? 0 : r.days <= 30 ? 1 : 2), pileH = (v) => v / 100 * T;
    /* seats: tall piles go to the left end of their step, so nothing in front hides the step behind */
    const steps = [0, 1, 2].map((z) => R.filter((r) => zone(r) === z).sort((a, b) => b.d60 - a.d60)), gap = 0.94, most = Math.max(...steps.map((s) => s.length)), half = most * gap / 2, zz = [2.0, 0, -2.0], yy = [0, 0.42, 0.84], seats = [];
    steps.forEach((L, z) => L.forEach((r, i) => seats.push({ r, z: zz[z], y: yy[z], x: -half + gap * (i + 0.5) + (z === 0 ? gap * 1.6 : z === 2 ? (most - L.length) * gap : 0) })));

    /* the steps: honed black stone, a hairline of light on each front edge, the day cut into it */
    const stone = new THREE.MeshStandardMaterial({ color: 0x07090a, metalness: 0.55, roughness: 0.32 }), Wd = half * 2 + 0.7;
    yy.forEach((y, z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(Wd, y + 0.4, 2.0), stone); m.position.set(0, (y - 0.4) / 2 - 0.0, zz[z]); scene.add(m);
      const lamp = new THREE.Mesh(new THREE.BoxGeometry(Wd, 0.014, 0.014), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.16, 0.95, 0.62).multiplyScalar(0.9) })); lamp.position.set(0, y - 0.004, zz[z] + 1.003); scene.add(lamp);
      const tx = print(1024, 96, (g, w, h) => { g.font = '600 62px ' + FONT; g.fillStyle = '#fff'; g.textBaseline = 'middle'; g.textAlign = 'right'; g.fillText(['7 days', '30 days', '60 days'][z], w - 8, h / 2 + 4); }, ctx.renderer);
      const lab = new THREE.Mesh(new THREE.PlaneGeometry(3.6, 0.3375), new THREE.MeshBasicMaterial({ map: tx, transparent: true, depthWrite: false, color: 0x7fd6b4 })); lab.position.set(Wd / 2 - 1.95, y - 0.21, zz[z] + 1.006); scene.add(lab); });
    const floor = new THREE.Mesh(new THREE.CircleGeometry(40, 64), new THREE.MeshStandardMaterial({ color: 0x010202, metalness: 0.7, roughness: 0.42, envMapIntensity: 0.3 })); floor.rotation.x = -Math.PI / 2; floor.position.y = -0.41; scene.add(floor);

    /* the straps: a hundred thin sheets you can see on the edge, an engraved top (our own rosette, no bank's note), a paper band round the middle */
    const rnd = H.rng(1228), list = [], ghosts = [], O = new THREE.Object3D();
    seats.forEach((s, k) => { const h = pileH(s.r.d60), sure = h * s.r.chance / 100, n = Math.max(1, Math.ceil(sure / T - 1e-6)); s.h = h; s.sure = sure; s.k = k; s.drop = 0; s.from = list.length;
      for (let i = 0; i < n; i++) list.push({ s, y: i * T, h: Math.min(T, Math.max(0.012, sure - i * T)) * 0.985, dx: (rnd() - 0.5) * 0.05, dz: (rnd() - 0.5) * 0.07, ry: (rnd() - 0.5) * 0.07, i }); s.n = n; });
    const N = list.length, face = print(512, 1024, (g, w, h) => {
      g.fillStyle = '#c9d6ce'; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgba(16,62,46,.62)'; g.lineWidth = 1.5;
      const ros = (cx, cy, r, a, b, m) => { for (let j = 0; j < m; j++) { g.beginPath(); for (let i = 0; i <= 360; i += 2) { const t = i * Math.PI / 180, q = r * (1 - j / m * 0.62) * (1 + 0.13 * Math.sin(a * t + j * 0.34) + 0.06 * Math.cos(b * t - j * 0.2)); g.lineTo(cx + Math.cos(t) * q, cy + Math.sin(t) * q); } g.stroke(); } };
      for (let i = 0; i < 74; i++) { g.beginPath(); for (let y = 40; y <= h - 40; y += 8) g.lineTo(40 + i * (w - 80) / 73 + Math.sin(y * 0.03 + i * 0.5) * 5, y); g.globalAlpha = 0.45; g.stroke(); } g.globalAlpha = 1;
      g.fillStyle = '#c9d6ce'; for (const y of [250, 774]) { g.beginPath(); g.arc(w / 2, y, 176, 0, 7); g.fill(); ros(w / 2, y, 158, 12, 5, 13); }
      g.lineWidth = 7; g.strokeStyle = 'rgba(12,54,40,.85)'; g.strokeRect(30, 30, w - 60, h - 60); g.lineWidth = 2; g.strokeRect(42, 42, w - 84, h - 84);
    }, ctx.renderer);
    const geo = new THREE.BoxGeometry(W, 1, D); geo.translate(0, 0.5, 0); const seed = new Float32Array(N), on = new Float32Array(N), tall = new Float32Array(N);
    list.forEach((q, i) => { seed[i] = rnd(); on[i] = 1; tall[i] = q.h; }); const onA = new THREE.InstancedBufferAttribute(on, 1); onA.setUsage(THREE.DynamicDrawUsage);
    geo.setAttribute('aS', new THREE.InstancedBufferAttribute(seed, 1)); geo.setAttribute('aO', onA); geo.setAttribute('aH', new THREE.InstancedBufferAttribute(tall, 1));
    const U = { uFace: { value: face } };
    const paper = patch(new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 0, roughness: 0.5, envMapIntensity: 0.42 }), { key: 'cs-paper', uniforms: U,
      vdecl: 'attribute float aS; attribute float aO; attribute float aH; varying vec3 vL; varying vec3 vN0; varying float vS; varying float vO; varying float vHh;', vert: 'vL = position; vN0 = normal; vS = aS; vO = aO; vHh = aH;',
      fdecl: 'varying vec3 vL; varying vec3 vN0; varying float vS; varying float vO; varying float vHh; uniform sampler2D uFace; float ph(float x){ return fract(sin(x * 57.31) * 43758.5453); }',
      color: `float topf = step(.5, vN0.y), along = abs(vN0.x) > .5 ? vL.z : vL.x; float hh = vL.y * vHh; float sh = hh * 200. + vS * 40. + .35 * sin(along * 9. + vS * 20.); float s2 = hh * 62. + vS * 9. + .22 * sin(along * 5. + vS * 30.); float f2 = fract(s2); float a2 = clamp(1.5 - fwidth(s2) * 1.2, 0., 1.); float id = floor(sh), f = fract(sh); float aa = clamp(1.4 - fwidth(sh) * 1.1, 0., 1.);
        float ln = mix(.62, mix(.28, 1., smoothstep(0., .34, f) * (.72 + .28 * ph(id))), aa); ln *= mix(.8, mix(.34, 1., smoothstep(0., .3, f2) * (.66 + .34 * ph(floor(s2)))), a2); vec3 edge = vec3(.46, .56, .50) * ln * (.9 + .1 * ph(id + 7.)); edge *= smoothstep(-.02, .13, vL.y) * .75 + .25;
        vec3 tp = texture2D(uFace, vec2(vL.x / ${W} + .5, vL.z / ${D} + .5)).rgb; tp = tp * tp * tp * .62; diffuseColor.rgb = mix(edge, tp, topf);
        float bd = 1. - smoothstep(.150, .154, abs(vL.z)); vec3 band = vec3(.62, .70, .66); float st = smoothstep(.105, .109, abs(vL.z)) * (1. - smoothstep(.129, .133, abs(vL.z))); band = mix(band, vec3(.03, .42, .27), st); diffuseColor.rgb = mix(diffuseColor.rgb, band, bd * step(abs(vN0.z), .5));
        diffuseColor.rgb *= mix(.55, 1., smoothstep(0., .3, vL.y + topf)) * mix(.12, 1., vO);`, glow: 'totalEmissiveRadiance += diffuseColor.rgb * vec3(.015, .03, .024) * vO;' });
    const mesh = new THREE.InstancedMesh(geo, paper, N); mesh.frustumCulled = false; mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage); scene.add(mesh);

    /* the frames: the part that may not come, and a pile that has not landed yet */
    const edges = (x, y0, y1, z) => { const a = W / 2 + 0.012, b = D / 2 + 0.012, c = [[-a, -b], [a, -b], [a, b], [-a, b]], q = []; for (let i = 0; i < 4; i++) { const [x0, z0] = c[i], [x1, z1] = c[(i + 1) % 4]; q.push(x + x0, y1, z + z0, x + x1, y1, z + z1, x + x0, y0, z + z0, x + x0, y1, z + z0); } return q; };
    const seg = [], col = []; seats.forEach((s) => { const e = edges(s.x, s.y + s.sure + 0.01, s.y + s.h + 0.01, s.z); s.g0 = col.length; seg.push(...e); for (let i = 0; i < e.length; i++) col.push([0.05, 0.42, 0.26][i % 3]); s.g1 = col.length; });
    const frame = lines(new Float32Array(seg), new Float32Array(col), P ? 1 : 1.1, { a: 0 }); scene.add(frame.mesh);

    let D0 = 60, sel = -1; const best = seats.find((s) => s.r.id === d.top.id);
    const tags = seats.map((s) => { const e = ctx.tag('<b></b><i></i>', s === best ? ACC : '#E4F2EB', ''); e.querySelector('b').textContent = s.r.short; const g = { el: e, i: e.querySelector('i'), s, key: s === best || (s.r.d60 >= 400 && (!P || s.r.d60 >= 900)), p: new THREE.Vector3(s.x, s.y + s.h + 0.28, s.z) }; return g; });
    const amount = () => { for (const g of tags) { const v = byDay(g.s.r, D0), x = ' ' + (v ? $(v) : 'day ' + g.s.r.days) + (g.s === best && v ? ' by day ' + D0 : ''); if (g.x !== x) { g.x = x; g.i.textContent = x; g.w = null; g.half = null; } } }; amount();
    const detail = (s) => ({ k: s.k, kick: s.r.kind, title: s.r.short, color: ACC, rows: [['By day 30', H.int(s.r.d30) + ' dollars'], ['By day 60', H.int(s.r.d60) + ' dollars'], ['First money', 'about day ' + s.r.days], ['Chance', s.r.chance + ' in 100'], ['Your time', s.r.hours + ' hours']].concat(s.r.ends ? [['Offer', ends(s.r)]] : []), note: 'The steps and links are under More.' });
    ctx.scrub({ walk: true, label: 'Days from now', n: 61, value: 60, fmt: (k) => 'Day ' + k, on: (k) => { D0 = k; amount(); if (ctx.redraw) ctx.redraw(); } });
    const M = new THREE.Matrix4(), q0 = new THREE.Quaternion(), sc = new THREE.Vector3(), po = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
    return filmed({
      scene, camera, target: new THREE.Vector3(0, P ? 1.6 : 1.75, 0.4), tags, passes: [new Grade({ exposure: 1.45, vignette: 0.3 })], frame: P ? { w: half + 1.25, h: 4.25 } : { w: half + 2.2, h: 4.5 },
      picks: () => seats.flatMap((s) => { const a = detail(s), n = Math.max(1, Math.min(6, Math.round(s.h / 0.6))); return Array.from({ length: n }, (_, i) => ({ ...a, p: new THREE.Vector3(s.x, s.y + s.h * (i + 0.5) / n, s.z) })); }),
      onPick: (it) => { sel = it ? it.k : -1; },
      update(t, dt) {
        const e = dt ? 1 - Math.exp(-dt * 6) : 1;
        for (const s of seats) { const want = s.r.days <= D0 && t > 0.15 + (s.r.days / 60) * 1.5 ? 1 : 0; s.drop += (want - s.drop) * (want ? e : dt ? 1 - Math.exp(-dt * 14) : 1); s.lit = (s.lit == null ? 1 : s.lit) + ((sel < 0 || sel === s.k ? 1 : 0.25) - (s.lit == null ? 1 : s.lit)) * e;
          const share = s.r.d60 ? H.clamp(byDay(s.r, D0) / s.r.d60, 0, 1) : 0, far = 1 - s.drop;                       /* before day 60 a growing pile (the shifts) is not at its full height yet */
          s.show = s.show == null ? share : s.show + (share - s.show) * e;
          for (let j = 0; j < s.n; j++) { const q = list[s.from + j], vis = s.drop > 0.01 && (q.y < s.sure * s.show - 0.004 || (j === 0 && s.show > 0)) ? 1 : 0; po.set(s.x + q.dx, s.y + q.y + far * far * (1.4 + j * 0.10), s.z + q.dz); q0.setFromAxisAngle(up, q.ry); sc.set(vis || 1e-4, vis ? q.h * Math.min(1, s.drop * 4) : 1e-4, vis || 1e-4); M.compose(po, q0, sc); mesh.setMatrixAt(s.from + j, M); on[s.from + j] = s.lit; } }
        mesh.instanceMatrix.needsUpdate = true; onA.needsUpdate = true; frame.opacity = 0.6 * H.ease((t - 1.2) / 1.4) * (sel < 0 ? 1 : 0.5);
        for (const g of tags) g.hide = t < 2;
      },
    }, { redraw: ctx.redraw });
  },
};
boot(hub);
