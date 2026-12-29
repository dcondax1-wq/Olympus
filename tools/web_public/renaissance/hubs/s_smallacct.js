/* Data hub "Small accounts" (night-1228, newhubs). Silver dollars that ARE the data (nq/hubs/smallacct.json, tools/hubs/smallacct_build.py):
 * every coin is one dollar put into one small account. What our own rule would hand back is the metal still there: a coin that loses is broken off
 * at exactly that share, with the lost part drawn as a red ghost; one that pays has more coins standing behind it. Best first.
 * The slider asks the honest question: how much of the rule's edge is still there. Public prices and tests only, never an account of his. */
import { boot, maybe, put, H, THREE } from './hubs.js?v=12';
import { Grade, backdrop } from './film.js?v=1';
import { filmed, lines } from './filmkit.js?v=6';
import { phone, sentence, box, el, links, print, patch, lightRoom, day, FONT } from './nh_kit.js?v=2';

const EDGE = ['none', 'half', 'full'], SAY = ['No edge left', 'Half the edge', 'Edge as tested'], DOC = document, TAU = Math.PI * 2, TH = 0.17;
const cents = (v) => (v == null ? '—' : v >= 1 ? '$' + v.toFixed(2) : Math.round(v * 100) + '¢'), $ = (v) => '$' + (v % 1 ? v.toFixed(2) : H.int(v));

/* the height of a straight crack so that the metal under it is exactly `a` of a round coin of radius 1 (area, not height) */
const crackY = (a) => { let lo = -1, hi = 1; for (let i = 0; i < 40; i++) { const y = (lo + hi) / 2, A = (Math.PI / 2 + y * Math.sqrt(1 - y * y) + Math.asin(y)) / Math.PI; if (A < a) lo = y; else hi = y; } return (lo + hi) / 2; };
/** a coin of radius 1 (or what is left of it): two faces, the reeded edge, and the raw broken face; aK = 1 on the break */
function coin(share, rnd, seg) {
  const P = [], N = [], K = [], I = [], z = TH / 2, whole = share >= 0.999; let pts = [];
  if (whole) for (let i = 0; i < seg; i++) { const a = i / seg * TAU; pts.push([Math.cos(a), Math.sin(a), 0]); }
  else {
    const y = crackY(Math.max(0.02, share)), a0 = Math.asin(y), n = Math.max(8, Math.round(seg * (Math.PI + 2 * a0) / TAU)), x0 = Math.cos(a0);
    for (let i = 0; i <= n; i++) { const a = Math.PI - a0 + (Math.PI + 2 * a0) * i / n; pts.push([Math.cos(a), Math.sin(a), 0]); }      // left shoulder, round the bottom, right shoulder
    const m = 34, w = [0, 0, 0].map(() => rnd() * TAU); let mean = 0; const q = [];
    for (let i = 1; i < m; i++) { const u = i / m, v = (0.055 * Math.sin(u * 9 + w[0]) + 0.03 * Math.sin(u * 23 + w[1]) + (rnd() - 0.5) * 0.05) * Math.sin(u * Math.PI) ** 0.5; q.push(v); mean += v; }
    mean /= q.length; for (let i = 0; i < q.length; i++) { const u = (i + 1) / m, x = x0 - 2 * x0 * u; let yy = y + q[i] - mean; yy = Math.min(yy, Math.sqrt(Math.max(0, 1 - x * x)) * 0.995); pts.push([x, yy, 1]); }      // the crack wanders round the true line, so the area stays right
  }
  const n = pts.length, add = (x, y, zz, nx, ny, nz, k) => { P.push(x, y, zz); N.push(nx, ny, nz); K.push(k); return P.length / 3 - 1; };
  const shape = pts.map((p) => new THREE.Vector2(p[0], p[1])), tri = THREE.ShapeUtils.triangulateShape(shape, []);
  for (const s of [1, -1]) { const b = P.length / 3; for (const p of pts) add(p[0], p[1], s * z, 0, 0, s, 0); for (const t of tri) I.push(...(s > 0 ? [b + t[0], b + t[1], b + t[2]] : [b + t[0], b + t[2], b + t[1]])); }
  for (let i = 0; i < n; i++) { const a = pts[i], c = pts[(i + 1) % n], raw = !whole && (a[2] || c[2]) ? 1 : 0; let nx = c[1] - a[1], ny = a[0] - c[0]; const l = Math.hypot(nx, ny) || 1; nx /= l; ny /= l;
    const na = raw ? [nx, ny] : [a[0], a[1]], nc = raw ? [nx, ny] : [c[0], c[1]], b = add(a[0], a[1], z, na[0], na[1], 0, raw); add(a[0], a[1], -z, na[0], na[1], 0, raw); add(c[0], c[1], z, nc[0], nc[1], 0, raw); add(c[0], c[1], -z, nc[0], nc[1], 0, raw); I.push(b, b + 1, b + 2, b + 1, b + 3, b + 2); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('aK', new THREE.Float32BufferAttribute(K, 1)); g.setIndex(I);
  g.userData.crack = pts.filter((p) => p[2]); return g;
}
/** the relief, as a height picture: a raised rim, beads, a ring of small letters, fine engine turning, a big 1 */
const relief = (r) => print(1024, 1024, (g, w) => {
  const c = w / 2; g.fillStyle = '#404040'; g.fillRect(0, 0, w, w); g.translate(c, c);
  g.lineWidth = 1.6; for (let j = 0; j < 46; j++) { g.strokeStyle = 'rgba(255,255,255,.13)'; g.beginPath(); for (let i = 0; i <= 240; i++) { const t = i / 240 * TAU, q = c * (0.70 - j * 0.0105) * (1 + 0.028 * Math.sin(18 * t + j * 0.42)); g.lineTo(Math.cos(t) * q, Math.sin(t) * q); } g.stroke(); }
  g.filter = 'blur(2px)'; g.strokeStyle = '#f0f0f0'; g.lineWidth = c * 0.075; g.beginPath(); g.arc(0, 0, c * 0.955, 0, TAU); g.stroke();
  g.fillStyle = '#c8c8c8'; for (let i = 0; i < 90; i++) { const a = i / 90 * TAU; g.beginPath(); g.arc(Math.cos(a) * c * 0.885, Math.sin(a) * c * 0.885, c * 0.0135, 0, TAU); g.fill(); }
  g.filter = 'blur(1px)'; g.fillStyle = '#d6d6d6'; g.font = '600 ' + c * 0.094 + 'px ' + FONT; g.textAlign = 'center'; g.textBaseline = 'middle'; const say = 'ONE DOLLAR IN  ·  WHAT COMES BACK  ·  '; for (let i = 0; i < say.length; i++) { const a = i / say.length * TAU - Math.PI * 0.75; g.save(); g.rotate(a); g.translate(0, -c * 0.795); g.fillText(say[i], 0, 0); g.restore(); }
  g.filter = 'blur(3px)'; g.fillStyle = '#404040'; g.beginPath(); g.arc(0, 0, c * 0.47, 0, TAU); g.fill(); g.strokeStyle = '#b8b8b8'; g.lineWidth = c * 0.016; g.beginPath(); g.arc(0, 0, c * 0.47, 0, TAU); g.stroke();
  g.fillStyle = '#ffffff'; g.font = '700 ' + c * 0.78 + 'px ' + FONT; g.fillText('1', 0, c * 0.03);
}, r);

const hub = {
  id: 'smallacct', still: 9, clear: 0x000000,
  bloom: { strength: 0.16, radius: 0.45, threshold: 1.0 },
  orbit: { yaw: -0.24, pitch: 0.2, dist: 24, minPitch: -0.05, maxPitch: 0.95, drift: 0.13 },
  async data() {
    const d = await maybe('../../nq/hubs/smallacct.json');
    if (!d || !(d.rows || []).length) throw new Error('no signal or no file yet. Open it again in a minute.');
    return { d };
  },
  text({ d }) {
    const t = d.rows[0];
    sentence(d.one); put('big', cents(t.back.half)); put('bigK', 'back per $1, the best one');
    const n = d.rows.length;
    put('win', d.pay + ' of ' + n); put('winK', 'Give back more than they cost, half the edge left'); put('ps', d.lose + ' in 100'); put('psK', 'Lose the whole fee, even at the best one'); put('no', d.rows.filter((r) => r.back.none >= 1).length + ' of ' + n); put('noK', 'Pay with no edge left');
    const fold = (host, cls, name, sub, v, texts, urls, steps) => { const x = el('details', 'cs-d'), s = el('summary', 'nh-r' + cls), l = el('span', '', name); if (sub) l.append(el('small', '', sub)); s.append(l, el('b', '', v)); x.append(s); for (const q of texts) if (q) x.append(el('p', 'nh-p', q)); if (steps && steps.length) { const o = el('ol', 'cs-o'); for (const q of steps) o.append(el('li', '', q)); x.append(o); } const k = el('p', 'cs-l'); links(k, urls); x.append(k); host.append(x); };
    const host = box('list'); host.textContent = '';
    for (const r of d.rows) fold(host, r.back.half >= 1 ? ' is-good' : ' is-bad', r.name, $(r.cost) + ' · passes ' + Math.round(r.pass.half) + ', gets paid ' + Math.round(r.paid.half) + ' of 100', cents(r.back.half), [r.why, $(r.cost) + ': ' + r.price + '.', 'Edge as tested: ' + cents(r.back.full) + ' back per $1. No edge: ' + cents(r.back.none) + '.' + (r.days ? ' About ' + r.days + ' days to a pass.' : '')], r.links);
    const more = box('more'); more.textContent = '';
    for (const g of d.more || []) { more.append(el('h2', 'nh-h', g.t)); if (g.note) more.append(el('p', 'nh-p', g.note)); const l = el('div', 'nh-list'); for (const r of g.rows) fold(l, ' is-' + r.tone, r.name, r.ends ? 'ends ' + day(r.ends) : '', r.v, [r.why, r.fees + '.'], r.links, r.steps); more.append(l); }
    put('means', d.means || ''); put('src', d.source + '. Prices read ' + day(d.asof) + '.');
  },
  build(ctx, { d }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(26, 1, 0.1, 400), lite = ctx.lite, P = phone(), R = d.rows.slice(0, /[?&]poster=1/.test(location.search) ? 6 : phone() ? 8 : 12), n = R.length, cols = P ? 3 : n > 8 ? 4 : Math.min(4, Math.ceil(n / 2)), rowsN = Math.ceil(n / cols);
    backdrop(scene, 0x04070a, 0x000000);
    /* the coins face you, so the light does too: a tall soft box to the left, a thin one to the right, a cool strip above */
    scene.environment = lightRoom(ctx.renderer, 0x0e1216, [[0xffffff, 4.2, -7, 6, 13, 9, 10], [0xdcecff, 3.4, 9, 2, 12, 1.4, 14], [0xffffff, 1.1, 2, -7, 13, 12, 2], [0xbfd9ff, 7, 0, 12, -9, 14, 1.6], [0xffffff, 6, -13, 2, -3, 1.6, 10], [0xffffff, 5, 13, 4, -4, 1.4, 9]]);
    const sun = new THREE.DirectionalLight(0xffffff, 0.9); sun.position.set(-6, 7, 7); scene.add(sun);
    const rel = relief(ctx.renderer), silver = patch(new THREE.MeshStandardMaterial({ color: 0xd4dade, metalness: 1, roughness: 0.2, envMapIntensity: 1.25 }), { key: 'sa-coin', uniforms: { uRel: { value: rel } },
      vdecl: 'attribute float aK; varying vec3 vL; varying vec3 vN0; varying float vK;', vert: 'vL = position; vN0 = normal; vK = aK;', fdecl: 'uniform mat3 normalMatrix; varying vec3 vL; varying vec3 vN0; varying float vK; uniform sampler2D uRel; float sh(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); } float rh(vec2 p){ return texture2D(uRel, p * .5 + .5).r; }',
      color: `float fc = step(.5, abs(vN0.z)); float hR = fc > .5 ? rh(vL.xy) : .5; diffuseColor.rgb *= mix(1., mix(.48, 1.12, smoothstep(.2, .8, hR)), fc); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.26, .10, .085), vK);`,
      rough: 'roughnessFactor = mix(roughnessFactor, .55, vK); roughnessFactor = mix(roughnessFactor, .30, step(.5, abs(vN0.z)) * step(length(vL.xy), .46));',
      normal: `if (abs(vN0.z) > .5) { vec2 p = vL.xy; float e = .0045; vec2 g = vec2(rh(p - vec2(e, 0.)) - rh(p + vec2(e, 0.)), rh(p - vec2(0., e)) - rh(p + vec2(0., e))) * 1.5 * sign(vN0.z); vec3 b = normalize(vec3(g, 1.)); normal = normalize(normalMatrix * vec3(b.xy * sign(vN0.z), b.z * sign(vN0.z))); }
        else if (vK < .5) { float a = atan(vL.y, vL.x), s = sin(a * 150.); float k = smoothstep(${(TH / 2).toFixed(3)}, ${(TH / 2 - 0.02).toFixed(3)}, abs(vL.z)); vec3 tg = vec3(-sin(a), cos(a), 0.); normal = normalize(normal + normalize(normalMatrix * tg) * s * .85 * k); }
        else { vec3 j = vec3(sh(floor(vL.xy * 34.)), sh(floor(vL.xz * 40. + 7.)), sh(floor(vL.yz * 38. + 3.))) - .5; normal = normalize(normal + normalMatrix * j * 1.1); }`,
      glow: 'totalEmissiveRadiance += vec3(1., .055, .03) * vK * .55;' });
    silver.side = THREE.DoubleSide;

    const DX = P ? 2.62 : 2.95, DY = P ? 3.12 : 3.2, SH = P ? 0.84 : 0.62, shelfM = new THREE.MeshStandardMaterial({ color: 0x06080a, metalness: 0.7, roughness: 0.4, envMapIntensity: 0.5 }), seats = [], seg = lite ? 96 : 160;
    const W = cols * DX + 0.2;
    for (let q = 0; q < rowsN; q++) { const y = (rowsN - 1 - q) * DY, m = new THREE.Mesh(new THREE.BoxGeometry(W, SH, 1.5), shelfM); m.position.set(0, y - SH / 2, -0.25); scene.add(m);
      const lamp = new THREE.Mesh(new THREE.BoxGeometry(W, 0.012, 0.012), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.35, 0.62, 0.9) })); lamp.position.set(0, y - 0.004, 0.502); scene.add(lamp); }
    R.forEach((r, i) => { const q = Math.floor(i / cols), k = i % cols, inRow = q === rowsN - 1 ? n - q * cols : cols; seats.push({ r, i, x: (k - (cols - 1) / 2) * DX + (inRow < cols ? 0 : 0), y: (rowsN - 1 - q) * DY + 0.98, g: new THREE.Group(), st: {} }); });
    const plate = (s) => { const w = 768, h = P ? 246 : 170, c = DOC.createElement('canvas'); c.width = w; c.height = h; const t = new THREE.CanvasTexture(c); t.anisotropy = 8; const m = new THREE.Mesh(new THREE.PlaneGeometry(DX * 0.96, DX * 0.96 * h / w), new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, color: 0xe6edf2 })); m.position.set(s.x, s.y - 0.98 - (P ? 0.43 : 0.33), 0.512); scene.add(m);
      return (v) => { const g = c.getContext('2d'); g.clearRect(0, 0, w, h); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = v == null ? '#9AA6B0' : v >= 1 ? '#BFE0FF' : '#FF8A80'; g.font = (P ? '600 98px ' : '600 78px ') + FONT; g.fillText(cents(v) + ' back', w / 2, P ? 62 : 48); g.fillStyle = '#C9D3DB'; let f = P ? 88 : 60; do { g.font = '500 ' + f + 'px ' + FONT; f -= 2; } while (g.measureText(s.r.short).width > w - 16 && f > 34); g.fillText(s.r.short, w / 2, P ? 178 : 124); t.needsUpdate = true; }; };

    let edge = 1, sel = -1; const trash = [];
    const state = (s, e) => { if (s.st[e]) return s.st[e]; const v = s.r.back[EDGE[e]], g = new THREE.Group(), rnd = H.rng(77 + s.i * 13 + e), full = Math.floor((v || 0) + 0.004), rest = (v || 0) - full, show = Math.min(full, 5), ghost = [], put1 = (share, k) => { const m = new THREE.Mesh(coin(share, rnd, seg), silver); trash.push(m.geometry); m.position.set(k * 0.17, k * 0.15, -k * 0.30); m.rotation.z = k ? (rnd() - 0.5) * 0.5 : 0; if (share < 0.999) m.rotation.z = (rnd() - 0.5) * 0.10; g.add(m); return m; };
      for (let k = 0; k < show; k++) put1(1, k); if (rest > 0.02 && show < 5) put1(rest, show);
      if (v != null && v < 1) { const y = crackY(Math.max(0.02, v)), a0 = Math.asin(y), q = 72, p = []; for (let i = 0; i < q; i++) { const a = a0 + (Math.PI - 2 * a0) * i / q, b = a0 + (Math.PI - 2 * a0) * (i + 1) / q; if (i % 3 === 2) continue; p.push(Math.cos(a), Math.sin(a), 0, Math.cos(b), Math.sin(b), 0); }
        const L = lines(new Float32Array(p), new THREE.Color(1, 0.10, 0.06), P ? 1.3 : 1.6, { a: 0.9 }); L.mesh.rotation.z = g.children.length ? g.children[0].rotation.z : 0; g.add(L.mesh); ghost.push(L); }
      s.g.add(g); return (s.st[e] = { g, ghost, v }); };
    for (const s of seats) { s.g.position.set(s.x, s.y, 0); scene.add(s.g); s.print = plate(s); s.turn = 0; }
    const apply = () => { for (const s of seats) { for (const k in s.st) s.st[k].g.visible = false; state(s, edge).g.visible = true; s.print(s.r.back[EDGE[edge]]); s.turn = ctx.still ? 0 : 1; } }; apply(); for (const s of seats) s.turn = 0;
    if (DOC.fonts && DOC.fonts.ready) DOC.fonts.ready.then(() => { for (const s of seats) s.print(s.r.back[EDGE[edge]]); if (ctx.redraw) ctx.redraw(); });
    ctx.scrub({ walk: true, label: 'Our edge', n: 3, value: 1, fmt: (k) => SAY[k], on: (k) => { if (k === edge) return; edge = k; apply(); if (ctx.redraw) ctx.redraw(); } });
    const detail = (s) => { const v = s.r.back[EDGE[edge]], p = s.r.pass[EDGE[edge]]; return { i: s.i, p: new THREE.Vector3(s.x, s.y, 0.1), kick: SAY[edge], title: s.r.short, color: v >= 1 ? '#BFE0FF' : '#FF8A80',
      rows: [['It costs', $(s.r.cost).slice(1) + ' dollars' ], ['One dollar in', v >= 1 ? v.toFixed(2) + ' dollars back' : Math.round(v * 100) + ' cents back']].concat(p == null ? [] : [['Our rule passes', Math.round(p) + ' of 100 times'], ['Gets paid', Math.round(s.r.paid[EDGE[edge]]) + ' of 100 times']]).concat(s.r.days ? [['Days to pass', 'about ' + s.r.days]] : []), note: s.r.why }; };
    const cy = ((rowsN - 1) * DY + 1.35) / 2 + 0.05;
    return filmed({
      scene, camera, target: new THREE.Vector3(0, cy, 0), tags: [], passes: [new Grade({ exposure: 1.15, vignette: 0.28 })], frame: { w: W / 2 + 0.25, h: rowsN * DY / 2 + 0.35 },
      picks: () => seats.flatMap((s) => { const a = detail(s); return [[0, 0], [0.55, 0], [-0.55, 0], [0, -0.55], [0, 0.5], [0, -1.25]].map(([u, v]) => ({ ...a, p: new THREE.Vector3(s.x + u, s.y + v, 0.1) })); }), onPick: (it) => { sel = it ? it.i : -1; },
      update(t, dt) {
        for (const s of seats) { const k = H.ease((t - 0.15 - s.i * 0.09) / 1.3); s.turn = Math.max(0, s.turn - dt * 1.6); const spin = s.turn * s.turn; s.g.rotation.y = (1 - k) * 3.4 + spin * TAU + (ctx.still ? 0 : Math.sin(t * 0.5 + s.i * 1.7) * 0.10) + (sel === s.i ? 0.25 : 0); s.g.position.y = s.y; s.g.visible = k > 0.001; }
      },
      dispose() { for (const g of trash) g.dispose(); },
    }, { redraw: ctx.redraw });
  },
};
boot(hub);
