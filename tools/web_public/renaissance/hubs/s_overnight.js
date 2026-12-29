/* Data hub "Overnight" (night-1228, lane looks-a). Five steel springs on one bar: the bar IS yesterday's 4 PM close, a spring is an overnight gap, and
 * the further the gap the further it is pulled out (down for a gap down, up for a gap up). The lit part of its coils IS how often NQ came back to that
 * close by 4 PM after the 100 real nights most like it (nq/hubs/overnight.json); the white collar is the fair coin. Type a gap and the spring of that
 * size becomes yours. No live price is shown. */
import { boot, json, put, oneLine, H, THREE } from './hubs.js?v=12';
import { studio, Grade, backdrop } from './film.js?v=1';
import { sun, hook, NOISE3, RoundedBox } from './look_kit.js?v=2';

const NEAR = 100;
const clockAt = (min) => { const h = Math.floor(min / 60) % 24; return ((h + 11) % 12 + 1) + ':' + String(Math.round(min % 60)).padStart(2, '0') + (h < 12 ? ' AM' : ' PM'); };
const pc = (x) => Math.round(x * 100) + '%';

/** the `k` nights whose opening gap is most like g (in usual days, + up / - down); same side only. -> indexes into D.nights */
export function like(N, g, k = NEAR) {
  const s = g < 0 ? -1 : 1, a = [];
  for (let i = 0; i < N.g.length; i++) if ((N.g[i] < 0 ? -1 : 1) === s) a.push(i);
  return a.sort((p, q) => Math.abs(N.g[p] - g * 100) - Math.abs(N.g[q] - g * 100)).slice(0, k);
}
/** what those nights did next: closed the gap by 4 PM / 10:30, went as far the other way (the coin), ended the day in the direction of the gap */
export function count(N, ix) {
  const n = ix.length; let f = 0, h = 0, c = 0, e = 0; const t = [];
  for (const i of ix) { if (N.t[i] >= 0) { f++; t.push(N.t[i]); if (N.t[i] < 12) h++; } if (N.o[i] >= Math.abs(N.g[i])) c++; if ((N.c[i] < 0) === (N.g[i] < 0)) e++; }
  t.sort((a, b) => a - b); const g = ix.map((i) => Math.abs(N.g[i])).sort((a, b) => a - b);
  return { n, fill: f / n, hour: h / n, coin: c / n, keep: e / n, t: t.length ? t[t.length >> 1] * 5 : null, lo: g[0] / 100, hi: g[n - 1] / 100 };
}
/** 95% range of a share (Wilson) */
export function range(p, n) { const z = 1.96, d = 1 + z * z / n, m = (p + z * z / 2 / n) / d, r = z * Math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d; return [m - r, m + r]; }

/** the day's range after the 250 nights whose own range was most like r (all in usual days): [quarter, middle, three quarters] */
export function dayAfter(N, r, k = 250) {
  const v = N.r.map((x, i) => [Math.abs(x - r * 100), i]).sort((a, b) => a[0] - b[0]).slice(0, k).map((x) => N.k[x[1]] / 100).sort((a, b) => a - b), at = (q) => { const p = q * (v.length - 1), i = Math.floor(p); return v[i] + (v[Math.min(v.length - 1, i + 1)] - v[i]) * (p - i); };
  return [at(0.25), at(0.5), at(0.75)];
}

const S = { side: 1, pts: 0, paint: null };
const bar = (id, k, w, v, u, c) => { const d = document.createElement('div'); d.innerHTML = '<span></span><span class="dw-tr"><i></i></span><span></span>'; d.children[0].textContent = k; const i = d.querySelector('i'); i.style.width = H.clamp(w, 0, 100) + '%'; if (c) i.style.setProperty('--c', 'var(' + c + ')'); if (u != null) { const e = document.createElement('u'); e.style.left = H.clamp(u, 0, 100) + '%'; d.children[1].appendChild(e); } d.children[2].textContent = v; document.getElementById(id).appendChild(d); };

function sheet(D) {
  const inp = document.getElementById('gap'), up = document.getElementById('up'), dn = document.getElementById('dn'), box = document.getElementById('like');
  const show = () => {
    const g = S.side * S.pts / D.typ_pts, c = count(D.nights, like(D.nights, g)), r = range(c.fill, c.n), dif = c.fill - c.coin, unsure = c.coin >= r[0] && c.coin <= r[1];
    up.setAttribute('aria-pressed', String(S.side > 0)); dn.setAttribute('aria-pressed', String(S.side < 0));
    put('big', pc(c.fill)); put('asof', 'came back by 4 PM');
    const u = S.pts / D.typ_pts, sz = u < 0.1 ? 'A tiny gap' : u < 0.25 ? 'A small gap' : u < 0.5 ? 'A usual gap' : u < 1 ? 'A big gap' : 'A huge gap';
    oneLine(sz + ' ' + (S.side > 0 ? 'up' : 'down') + '. After the ' + c.n + ' nights most like it, NQ came back to yesterday\'s close ' + Math.round(c.fill * 100) + ' times in 100. It went as far the other way ' + Math.round(c.coin * 100) + ' times' + (unsure ? ': close to a coin toss.' : dif > 0 ? ': a lean back, not a promise.' : ': a lean onward, not a promise.'));
    put('likeLine', H.int(S.pts) + ' points ($' + H.int(Math.round(S.pts) * 2) + ' on one micro) is ' + u.toFixed(2) + ' of a usual day (' + H.int(D.typ_pts) + ' points lately). These ' + c.n + ' nights opened ' + c.lo.toFixed(2) + ' to ' + c.hi.toFixed(2) + ' of a usual day ' + (S.side > 0 ? 'up' : 'down') + '.');
    box.textContent = '';
    bar('like', 'Back by 10:30', c.hour * 100, pc(c.hour)); bar('like', 'Back by 4 PM', c.fill * 100, pc(c.fill), c.coin * 100); bar('like', 'Day went on', c.keep * 100, pc(c.keep), 50, '--dw-rose');
    put('likeN', (c.t == null ? 'None came back.' : 'When it came back, half did so by ' + clockAt(570 + c.t) + '.') + ' The 95% range on ' + pc(c.fill) + ' is ' + pc(r[0]) + ' to ' + pc(r[1]) + '. Lines: the fair coin. "Day went on" = 9:30 to 4 PM ended in the direction of the gap.');
    inp.setAttribute('aria-valuetext', S.pts + ' points ' + (S.side > 0 ? 'up' : 'down'));
    if (S.paint) S.paint(g, c);
  };
  const set = (p, w) => { S.pts = H.clamp(p, 0, 5000); if (w !== false) inp.value = String(Math.round(S.pts)); show(); };
  const step = (d) => set(Math.max(0, Math.round(S.pts / 25) * 25 + d * (S.pts + d >= 200 ? 50 : 25)));
  document.getElementById('gDn').addEventListener('click', () => step(-1)); document.getElementById('gUp').addEventListener('click', () => step(1));
  up.addEventListener('click', () => { S.side = 1; show(); }); dn.addEventListener('click', () => { S.side = -1; show(); });
  inp.addEventListener('focus', () => inp.select());
  inp.addEventListener('input', () => { const v = parseFloat(inp.value.replace(',', '.')); if (isFinite(v)) { if (v < 0) S.side = -1; set(Math.abs(v), false); } });
  inp.addEventListener('change', () => set(S.pts));
  S.set = (g) => { S.side = g < 0 ? -1 : 1; set(Math.abs(g) * D.typ_pts); };
  const last = D.nights.g[D.nights.g.length - 1] / 100; S.set(last); S.last = last;
}

function sizer(D) {
  const inp = document.getElementById('nr'), U = D.typ_pts, five = (x) => H.int(Math.round(x * U / 5) * 5); let p = 0;
  const set = (x, w) => { p = H.clamp(x, 1, 5000); if (w !== false) inp.value = String(Math.round(p)); const q = dayAfter(D.nights, p / U); put('dayPts', five(q[1]) + ' point day'); put('dayMid', 'half: ' + five(q[0]) + ' to ' + five(q[2])); };
  const step = (d) => set(Math.round(p / 25) * 25 + d * 25);
  document.getElementById('nDn').addEventListener('click', () => step(-1)); document.getElementById('nUp').addEventListener('click', () => step(1));
  inp.addEventListener('focus', () => inp.select()); inp.addEventListener('change', () => set(p)); inp.addEventListener('input', () => { const v = parseFloat(inp.value.replace(',', '.')); if (isFinite(v) && v > 0) set(v, false); });
  set(D.nights.r[D.nights.r.length - 1] / 100 * U);
}

function words(D) {
  sizer(D);
  const wk = D.weekend; put('wkLine', 'The weekend is no different: Monday gaps closed ' + Math.round(wk.mon.fill) + ' in 100 (' + wk.mon.n + ' weekends), the other nights ' + Math.round(wk.rest.fill) + '.');
  put('span', H.int(D.n) + ' nights to ' + H.md(D.to) + ', ' + D.to.slice(0, 4));
  const B = D.buckets, nm = ['Under 0.1', '0.1 to 0.25', '0.25 to 0.5', '0.5 to 1', 'Over 1 day'], b = B[4];
  put('fillLine', 'Small ones do, big ones mostly do not, and that is size, not magic: a near line gets touched more. Only past half a usual day is there a small extra pull: ' + Math.round(b.fill) + ' in 100 against ' + Math.round(b.coin) + ' for gaps over a full day, on ' + b.n + ' nights.');
  B.forEach((r, i) => bar('fill', nm[i], r.fill, Math.round(r.fill) + '% of ' + r.n, r.coin));
  const F = D.fade; put('betLine', 'Not proven. On paper, going for yesterday\'s close at 9:30 after a gap over half a usual day, stop as far as the goal, made ' + F.avg.toFixed(2) + ' of the risk per try before costs, ' + F.n + ' tries. The honest range is ' + F.ci[0].toFixed(2).replace('-', '−') + ' to +' + F.ci[1].toFixed(2) + ': zero is inside it.');
  const z = D.size, q = ['Quietest nights', 'Quiet', 'Loud', 'Loudest nights'];
  put('sizeLine', 'Yes, this one is real. After the loudest quarter of nights the day ran ' + z.day[3].toFixed(2) + ' of its usual size, after the quietest ' + z.day[0].toFixed(2) + '. It held in every year since ' + z.years[0][0] + '.');
  z.day.forEach((v, i) => bar('size', q[i], v / 1.5 * 100, v.toFixed(2) + 'x day', 1 / 1.5 * 100));
  put('sizeN', 'The line is a usual day. Checked on ' + z.check.n + ' later days, each judged only from the nights before it: the night explains ' + Math.round(z.check.explains) + '% of why one day is bigger than another. The half-of-days range above held ' + Math.round(z.check.middle) + ' of 100 of those days; 50 would be perfect. Useful for size, silent on direction.');
  const E = D.edges; put('edgeLine', 'Nearly every day breaks one end of the night: only ' + Math.round(E.none) + ' in 100 stay inside. But ' + Math.round(E.both) + ' in 100 break both, so the first break is not the answer.');
  bar('edge', 'One end', E.one, Math.round(E.one) + '%', E.one_other); bar('edge', 'Both ends', E.both, Math.round(E.both) + '%', E.both_other); bar('edge', 'Neither', E.none, Math.round(E.none) + '%', E.none_other);
  { const p = document.createElement('p'); p.className = 'dw-dim'; p.textContent = 'The line is the same count with a different day put after each night: ' + H.int(E.n) + ' days.'; document.getElementById('edge').after(p); }
  const h = D.hold, sg = (x) => (x < 0 ? '−' : '+') + Math.abs(x).toFixed(1) + '%', mx = Math.max(...h.rows.flatMap((r) => [Math.abs(r.night), Math.abs(r.day)])), hb = document.getElementById('hold');
  put('holdLine', 'All nights together: ' + sg(h.night) + '. All days, 9:30 to 4 PM: ' + sg(h.day) + '. The nights look better, but the years disagree and luck can do this.');
  const row = (a, r, n, d) => { const e = document.createElement('div'); e.innerHTML = '<span></span><span class="dw-pm"></span><span></span><span></span>'; e.children[0].textContent = a; e.children[2].textContent = n; e.children[3].textContent = d; if (!r) e.className = 'dw-h'; else for (const v of [r.night, r.day]) { const i = document.createElement('i'), w = Math.abs(v) / mx * 50; i.style.width = w + '%'; i.style.left = (v < 0 ? 50 - w : 50) + '%'; e.children[1].appendChild(i); } if (!r) e.children[1].classList.remove('dw-pm'); hb.appendChild(e); };
  row('', null, 'Nights', 'Days'); for (const r of h.rows) row(String(r.y), r, sg(r.night), sg(r.day));
  put('holdN', 'Moves added up, nothing bought, no costs. An average night is ' + h.night_avg.toFixed(3) + '%, range ' + h.night_ci[0].toFixed(3).replace('-', '−') + ' to ' + h.night_ci[1].toFixed(3) + '%: zero is inside it.');
  put('src', 'Source: ' + D.source + ', ' + D.from + ' to ' + D.to + '. ' + D.notes.join(' ') + ' A usual day = the middle 9:30 to 4 PM range of the ' + D.typ_n + ' days before it.');
}

const HUB = {
  id: 'overnight', still: 6, clear: 0x000000, bloom: { strength: 0.42, radius: 0.55, threshold: 0.6 },
  orbit: { yaw: -0.3, pitch: 0.1, dist: 30, minPitch: -0.2, maxPitch: 1.1, drift: 0.07 },
  data: () => json('../../nq/hubs/overnight.json').catch(() => { document.body.classList.add('dw-nodata'); throw new Error('the nightly file has not reached this phone yet'); }),
  text(D) { words(D); sheet(D); },

  build(ctx, D) {
    const { lite, tag, still } = ctx, phone = innerWidth < 900, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(20, 1, 0.5, 300);
    let calm = still; try { calm = calm || matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ }
    const PITCH = 1.82, R0 = 0.56, L0 = 1.35, K = 4.3, BAR = 4.15, COILS = 20, WIRE = 0.082, B5 = D.buckets, n = B5.length, X = (i) => (i - (n - 1) / 2) * PITCH;
    const pull = (g) => { const a = Math.abs(g); return L0 + K * (a < 1.3 ? a : 1.3 + 0.12 * (1 - Math.exp(-(a - 1.3)))); };                    // past 1.3 usual days it hardly gets longer: the picture has to fit
    backdrop(scene, 0x04080b, 0x000000); scene.environment = studio(ctx.renderer, { keyK: 7, rim: 0xc4f0ea, rimK: 12, fill: 0x5f8f96, fillK: 0.9, room: 0x04070a });
    const key = sun(ctx.renderer, scene, { from: [-8, 9, 15], size: 8, k: 2.2, map: lite ? 1024 : 2048, soft: 4, nb: 0.02, bias: -0.0005 });

    /* the wall: black stone that takes the shadows */
    const wall = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), hook(new THREE.MeshStandardMaterial({ color: 0x030506, roughness: 0.75, metalness: 0, envMapIntensity: 0.1 }), { vHead: 'varying vec3 vQ;', vMain: 'vQ = position;', fHead: 'varying vec3 vQ; ' + NOISE3,
      fColor: 'float mm = k3(vQ * 1.1) * .6 + k3(vQ * 5.3) * .3 + k3(vQ * 31.) * .25; diffuseColor.rgb *= (.35 + 1.15 * mm) * smoothstep(13., 3., length(vQ.xy * vec2(1., .8)));' })); wall.position.z = -1.5; wall.receiveShadow = true; scene.add(wall);

    /* the bar: yesterday's close. Ground steel with a clamp for every spring */
    const steel = (c, q, o = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: q, metalness: 1, ...o }), bar = new THREE.Group(); scene.add(bar);
    const add = (to, g, m) => { const x = new THREE.Mesh(g, m); x.castShadow = x.receiveShadow = true; to.add(x); return x; }, W = n * PITCH + 0.5;
    add(bar, new RoundedBox(W, 0.44, 0.7, 0.07, 3), hook(steel(0x8d99a4, 0.3), { vHead: 'varying vec3 vQ;', vMain: 'vQ = position;', fHead: 'varying vec3 vQ; ' + NOISE3, fColor: 'float br = k3(vec3(vQ.x * 1.6, vQ.y * 90., vQ.z * 90.)); diffuseColor.rgb *= .72 + .5 * br;', fRough: 'roughnessFactor *= .8 + .5 * br;' }));
    for (let i = 0; i < n; i++) { add(bar, new THREE.CylinderGeometry(R0 + 0.16, R0 + 0.16, 0.62, 48), steel(0x222a31, 0.34)).position.x = X(i); add(bar, new THREE.CylinderGeometry(0.1, 0.1, 0.05, 6).rotateX(Math.PI / 2), steel(0xaab6c0, 0.25)).position.set(X(i) + PITCH / 2, 0, 0.36); }
    const glow = add(bar, new THREE.BoxGeometry(W - 0.3, 0.022, 0.02), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.75, 1.0, 0.95) })); glow.position.set(0, -0.13, 0.355); glow.castShadow = false;

    /* one spring: a wire wound twenty times, bent into shape on the graphics card so it can be pulled without new geometry */
    const SU = lite ? 420 : phone ? 640 : 900, SV = lite ? 7 : 10, sp = new Float32Array((SU + 1) * (SV + 1) * 3), ix = [];
    for (let a = 0, o = 0; a <= SU; a++) for (let b = 0; b <= SV; b++) { sp[o++] = a / SU; sp[o++] = b / SV * Math.PI * 2; sp[o++] = 0; }
    for (let a = 0; a < SU; a++) for (let b = 0; b < SV; b++) { const q = a * (SV + 1) + b, w = q + SV + 1; ix.push(q, w, q + 1, q + 1, w, w + 1); }
    const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(sp, 3)); sg.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(sp.length).fill(1), 3)); sg.setIndex(ix);
    const HEL = `uniform float uL; varying float vS; varying vec3 vN2; vec3 hx(float s, float v, out vec3 nn){ float e = clamp((s - .045) / .91, 0., 1.), th = s * ${(COILS * Math.PI * 2).toFixed(4)}, y = -(e * (uL - ${(WIRE * 4).toFixed(3)}) * 1. + ${(WIRE * 2).toFixed(3)} * sign(uL) * step(.001, s)), sl = (s > .045 && s < .955) ? uL / .91 / ${(COILS * Math.PI * 2).toFixed(4)} : 0.;
        vec3 ra = vec3(cos(th), 0., sin(th)), tg = normalize(vec3(-sin(th) * ${R0}, -sl, cos(th) * ${R0})), bi = normalize(cross(tg, ra)); nn = ra * cos(v) + bi * sin(v); return ra * ${R0} + vec3(0., y, 0.) + nn * ${WIRE}; }`;
    const springs = B5.map((b, i) => {
      const g = new THREE.Group(); g.position.x = X(i); scene.add(g); const U = { uL: { value: 1 }, uF: { value: 0 }, uC: { value: 0.5 }, uK: { value: 0.4 }, uP: { value: -1 } };
      const m = hook(steel(0xffffff, 0.24, { side: THREE.DoubleSide }), { u: U, vHead: HEL, vMain: 'vec3 nn; transformed = hx(position.x, position.y, nn); vS = position.x; vN2 = nn; vNormal = normalize(normalMatrix * nn);', fHead: 'uniform float uF; uniform float uK; uniform float uP; varying float vS; varying vec3 vN2;',
        fColor: `float pw = fwidth(vS), on = smoothstep(uF + pw, uF - pw, vS) * step(.0005, uF); diffuseColor.rgb = mix(vec3(.30, .35, .40), vec3(.02, .14, .115), on);`,
        fGlow: `float fc = max(dot(normalize(vNormal), normalize(vViewPosition)), 0.); totalEmissiveRadiance += on * mix(vec3(.0, .34, .26), vec3(.16, 1., .78), pow(fc, 4.)) * (uK * (.22 + .85 * fc * fc) + .5 * uK * exp(-pow((vS - uP) * 22., 2.)));`, key: 'ov-spring' });
      const dm = hook(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), { u: U, vHead: HEL, vMain: 'vec3 nn; transformed = hx(position.x, position.y, nn); vS = 0.; vN2 = nn;', key: 'ov-depth' });
      const mesh = new THREE.Mesh(sg, m); mesh.customDepthMaterial = dm; mesh.castShadow = mesh.receiveShadow = true; mesh.frustumCulled = false; g.add(mesh);
      const bob = new THREE.Group(); g.add(bob); add(bob, new THREE.CylinderGeometry(R0 + 0.15, R0 + 0.15, 0.5, 56), steel(0x39434c, 0.3)); for (const y of [-0.2, 0.2]) add(bob, new THREE.TorusGeometry(R0 + 0.15, 0.022, 8, 64).rotateX(Math.PI / 2).translate(0, y, 0), steel(0xb8c4ce, 0.22));
      const ringM = new THREE.MeshBasicMaterial({ color: 0xffffff }), ring = new THREE.Mesh(new THREE.TorusGeometry(R0 + 0.15, 0.024, 10, 64).rotateX(Math.PI / 2), ringM); g.add(ring);
      return { i, g, U, bob, ring, ringM, L: 0.7, v: 0, to: 1, f: 0, fT: 0, c: 0.5, cT: 0.5, k: 0.3 };
    });

    const tags = [], mt = (h, c, key, right) => { const o = { el: tag(h, c, right ? 'r' : ''), p: new THREE.Vector3(), key, hide: true }; tags.push(o); return o; };
    const yours = mt('<b></b> <i></i>', '#FFFFFF', true, true), near = mt('<b></b> <i></i>', '#9FD8CC', true), farT = mt('<b></b> <i></i>', '#9FD8CC', true, true), shut = mt("Yesterday's close", '#BFF7EC', true);
    const MIDS = [0.05, 0.17, 0.37, 0.72, 1.3], five = (u) => H.int(Math.round(u * D.typ_pts / 5) * 5), say = (t, a, b) => { t.el.querySelector('b').textContent = a; t.el.querySelector('i').textContent = b; t.w = null; };
    let mine = 0, dir = S.side > 0 ? 1 : -1, face = dir, sel = -1;
    const aim = (g0, c0) => {
      const u = Math.abs(g0); face = g0 > 0 || (g0 === 0 && S.side > 0) ? 1 : -1; mine = Math.max(0, B5.findIndex((b) => u < b.hi)); if (u >= B5[n - 1].lo) mine = n - 1;
      springs.forEach((q, i) => { q.u = i === mine ? u : MIDS[i]; q.r = i === mine && c0 ? c0 : count(D.nights, like(D.nights, face * q.u)); q.to = pull(q.u); q.fT = q.r.fill; q.cT = q.r.coin; });
      const p = (q) => Math.round(q.r.fill * 100) + '% came back', a = springs[mine], lastN = S.last != null && Math.abs(g0 - S.last) < 0.004;
      say(yours, H.int(S.pts) + ' points' + (lastN ? ', ' + H.md(D.nights.d[D.nights.d.length - 1]) : ''), Math.round(a.r.fill * 100) + '%'); const lo = springs[mine === 0 ? 1 : 0], hi = springs[mine === n - 1 ? n - 2 : n - 1]; near.q = lo; farT.q = hi; yours.q = a;
      say(near, five(lo.u) + ' points', Math.round(lo.r.fill * 100) + '%'); say(farT, five(hi.u) + ' points', Math.round(hi.r.fill * 100) + '%');
    };
    S.paint = (g0, c) => { aim(g0, c); if (still) { snap(); ctx.redraw(); } };
    const snap = () => { dir = face; for (const q of springs) { q.L = q.to; q.v = 0; q.f = q.fT; q.c = q.cT; } };
    aim(S.side * S.pts / D.typ_pts, null); if (calm) snap(); else for (const q of springs) q.f = 0;

    return {
      scene, camera: cam, target: new THREE.Vector3(0, 0, 0), tags, passes: [new Grade({ exposure: 1.15 })], frame: { w: W / 2 + 0.25, h: 4.75 },
      picks: () => springs.map((q) => ({ i: q.i, g: q.u * face, p: new THREE.Vector3(X(q.i), bar.position.y + dir * q.L * 0.6, 0.4), title: 'About ' + five(q.u) + ' points ' + (face < 0 ? 'down' : 'up'), kick: 'The ' + q.r.n + ' nights most like it', color: '#5FE3C8',
        rows: [['Back by 10:30', pc(q.r.hour)], ['Back by 4 PM', pc(q.r.fill)], ['As far the other way', pc(q.r.coin)], ['9:30 to 4 PM went on', pc(q.r.keep)]] })),
      onPick(it) { sel = it ? it.i : -1; if (it && it.i !== mine) S.set(it.g); },
      update(t, dt) {
        const h = Math.min(dt || 0, 0.05), go = calm || !dt; if (go) snap(); else dir += (face - dir) * (1 - Math.exp(-h * 5)); let mv = go || Math.abs(face - dir) > 1e-3;
        bar.position.y = -dir * BAR; glow.position.y = dir * 0.13;
        springs.forEach((q, i) => {
          if (!go) { const late = t < i * 0.05; for (let s = 0; s < 2 && !late; s++) { q.v += ((q.to - q.L) * 95 - q.v * 9) * h / 2; q.L += q.v * h / 2; } q.f += (q.fT - q.f) * (1 - Math.exp(-h * (late ? 0 : 5))); q.c += (q.cT - q.c) * (1 - Math.exp(-h * 5)); if (Math.abs(q.v) > 0.01) mv = true; }
          const own = i === mine, L = dir * (q.L + (calm || !own ? 0 : 0.035 * Math.sin(t * 1.7))); q.k += ((own ? 1.25 : 0.5) - q.k) * (go ? 1 : 1 - Math.exp(-h * 7));
          q.g.position.y = bar.position.y + dir * 0.3; q.U.uL.value = -L; q.U.uF.value = q.f; q.U.uK.value = q.k; q.U.uP.value = calm || !own ? -9 : (t % 4.5) / 4.5 * 1.5 - 0.2; q.bob.position.y = L + dir * 0.22; q.ring.position.y = L * H.clamp(q.c, 0.03, 0.97); q.ringM.color.setScalar(own ? 1 : 0.3);
        });
        if (mv) key.call();
        for (const g of [yours, near, farT]) if (g.q) { const q = g.q; g.p.set(X(q.i) + (g === near ? -0.45 : -0.1), q.g.position.y + q.bob.position.y + dir * 0.35, 0.6); g.hide = !calm && t < 0.9; }
        shut.p.set(-W / 2 + 0.4, bar.position.y - dir * 0.3, 0.4); shut.hide = !calm && t < 0.9;
      },
      dispose() { sg.dispose(); },
    };
  },
};

if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
export default HUB;
