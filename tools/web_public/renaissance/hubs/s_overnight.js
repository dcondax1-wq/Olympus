/* Data hub "Overnight" (wave 12-26, lane d-world). 250 real nights as one woven sheet over dark water: the water IS yesterday's 4 PM close, a thread
 * is one night (left edge to the bright line at 9:30) and the day after it (to 4 PM), its height IS the distance from that close in "usual days"
 * (nq/hubs/overnight.json). Nights are lined up from the biggest gap up to the biggest gap down, so the sheet twists. A spark on the water is where
 * the day came back to the close. Type a gap: the nights like it stay lit and are counted, next to the fair coin. No live price is shown. */
import { boot, json, put, oneLine, H, THREE } from './hubs.js?v=11';
import { GLSL, lines, segs, filmed } from './filmkit.js?v=5';

const T = 44, OPEN = 30, W = 26, D0 = 24, HY = typeof innerWidth === 'number' && innerWidth < 900 ? 7.6 : 5.2, NEAR = 100, tx = (i) => (i <= OPEN ? -0.5 + 0.54 * (i + 1) / (OPEN + 1) : 0.04 + 0.46 * (i - OPEN) / (T - 1 - OPEN)) * W;      // the day gets more room than the clock gives it
// point i = 6 PM + (i + 1) half hours; 30 = the 9:30 open, 43 = 4 PM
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
  id: 'overnight', still: 6, bloom: { strength: 0.38, radius: 0.55, threshold: 0.45 },
  orbit: { yaw: -0.44, pitch: 0.30, dist: 62, minPitch: 0.06, maxPitch: 1.45, minDist: 26, maxDist: 110, drift: 0.07 },
  data: () => json('../../nq/hubs/overnight.json').catch(() => { document.body.classList.add('dw-nodata'); throw new Error('the nightly file has not reached this phone yet'); }),
  text(D) { words(D); sheet(D); },

  build(ctx, D) {
    const { lite, tag } = ctx, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(28, 1, 1, 400), n = D.rope.length, off = D.nights.g.length - n;
    const time = { value: 0 }, order = D.rope.map((_, i) => i).sort((a, b) => D.nights.g[off + b] - D.nights.g[off + a]);
    const zOf = (r) => (r / (n - 1) - 0.5) * D0, y = (v) => { const u = v / 100, a = Math.abs(u); return Math.sign(u) * (a < 1.6 ? a : 1.6 + (a - 1.6) * 0.35) * HY; };        // past 1.6 usual days the height is squeezed
    const rank = new Float32Array(n); order.forEach((i, r) => { rank[i] = r; });

    /* the water: the threads' own light mirrored in it is drawn by a second, flipped copy of the sheet */
    const water = new THREE.Mesh(new THREE.PlaneGeometry(W * 3, D0 * 3).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uT: time },
      vertexShader: 'varying vec3 vW; void main(){ vW = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
      fragmentShader: GLSL + `uniform float uT; varying vec3 vW; void main(){ vec3 V = normalize(cameraPosition - vW); vec2 p = vW.xz; float e = .05, a = fbm2(p * .55 + uT * .10), dx = fbm2(p * .55 + vec2(e, 0.) + uT * .10) - a, dz = fbm2(p * .55 + vec2(0., e) + uT * .10) - a;
          vec3 n = normalize(vec3(-dx * 2.2, 1., -dz * 2.2)); float dawn = exp(-pow((p.x - ${tx(OPEN).toFixed(3)}) / 1.5, 2.)), day = smoothstep(${(tx(OPEN) - 1).toFixed(2)}, ${(tx(OPEN) + 3).toFixed(2)}, p.x);
          vec3 L = normalize(vec3(.5, .55, -.65)); float sp = pow(max(dot(reflect(-L, n), V), 0.), 60.), fr = pow(1. - max(dot(n, V), 0.), 4.);
          vec3 c = mix(vec3(.004,.010,.020), vec3(.010,.040,.046), day) + vec3(.10,.42,.40) * sp * (.10 + .9 * day) * .5 + vec3(.03,.12,.14) * fr * .5 + vec3(.20,.75,.68) * dawn * .035;
          float ed = smoothstep(1., .72, abs(p.x) / ${(W * 0.72).toFixed(2)}) * smoothstep(1., .72, abs(p.y) / ${(D0 * 0.72).toFixed(2)}); gl_FragColor = vec4(film(c), .74 * ed); }` }));
    water.renderOrder = 2;

    /* the threads: ribbons with a real width in points; lit = it belongs to the nights like the typed one */
    const nS = T, seg = n * nS, A = new Float32Array(seg * 3), Bv = new Float32Array(seg * 3), I = new Float32Array(seg * 3); let k = 0;
    const lit = new Float32Array(n).fill(1), litTex = new THREE.DataTexture(new Float32Array(n * 4), n, 1, THREE.RGBAFormat, THREE.FloatType);
    D.rope.forEach((p, i) => {
      const z = zOf(rank[i]); let px = tx(-1), py = 0;
      for (let j = 0; j < T; j++) { const x = tx(j), q = y(p[j]); A.set([px, py, z], k * 3); Bv.set([x, q, z], k * 3); I.set([i, j - 1, j], k * 3); k++; px = x; py = q; }
    });
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    g.setAttribute('iA', new THREE.InstancedBufferAttribute(A, 3)); g.setAttribute('iB', new THREE.InstancedBufferAttribute(Bv, 3)); g.setAttribute('iI', new THREE.InstancedBufferAttribute(I, 3)); g.instanceCount = seg;
    const vp = { value: new THREE.Vector2(390, 844) }, grow = { value: 1 }, far = { value: 62 }, gain = { value: 1 };
    const mk = (flip) => { const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uVP: vp, uLit: { value: litTex }, uT: time, uG: grow, uFar: far, uK: gain, uF: { value: flip } },
      vertexShader: `attribute vec3 iA; attribute vec3 iB; attribute vec3 iI; uniform vec2 uVP; uniform float uF; uniform sampler2D uLit; varying vec3 vP; varying float vJ; varying float vS; varying float vH; varying vec4 vL; varying float vD;
        void main(){ vec3 f = vec3(1., uF, 1.); vec4 a = projectionMatrix * viewMatrix * vec4(iA * f, 1.), b = projectionMatrix * viewMatrix * vec4(iB * f, 1.); vL = texture2D(uLit, vec2((iI.x + .5) / ${n.toFixed(1)}, .5));
          if (a.w < .1 || b.w < .1) { gl_Position = vec4(2., 2., 2., 1.); return; } vec2 d = (b.xy / b.w - a.xy / a.w) * uVP; float l = length(d); d = l > 1e-4 ? d / l : vec2(1., 0.);
          float hw = .55 + vL.x * .35 + vL.y * 1.1 + 1.; vec4 p = mix(a, b, position.x); p.xy += (vec2(-d.y, d.x) * position.y * hw + d * (position.x * 2. - 1.) * .3) / uVP * 2. * p.w;
          vS = position.y * hw; vH = hw; vP = mix(iA, iB, position.x); vJ = mix(iI.y, iI.z, position.x); vD = a.w; gl_Position = p; }`,
      fragmentShader: `uniform float uF; uniform float uG; uniform float uFar; uniform float uK; varying vec3 vP; varying float vJ; varying float vS; varying float vH; varying vec4 vL; varying float vD;
        void main(){ if (vJ > uG * ${T.toFixed(1)}) discard; float a = smoothstep(vH, vH - 1.2, abs(vS)), day = smoothstep(${(OPEN - 1.2).toFixed(1)}, ${(OPEN + 0.6).toFixed(1)}, vJ), h = clamp(abs(vP.y) / ${(HY * 1.4).toFixed(2)}, 0., 1.);
          vec3 up = mix(vec3(.12,.30,.62), vec3(.25,.95,.80), day), dn = mix(vec3(.30,.20,.62), vec3(1.,.36,.46), day), c = mix(dn, up, smoothstep(-.35, .35, vP.y));
          c *= (.35 + .65 * h) * (.55 + .45 * day); c *= mix(.30, 1.15, vL.x); c = mix(c, vec3(1.), vL.y * .85); c += vec3(.6,1.,.95) * exp(-pow((vJ - ${(OPEN - 0.5).toFixed(1)}) / .5, 2.)) * .30 * vL.x;
          c *= mix(1., .45, clamp((vD - uFar) / 16. + .4, 0., 1.)) * (uF < 0. ? .16 : 1.) * mix(uK, 1., vL.y); gl_FragColor = vec4(c * a, 1.); }` }); const o = new THREE.Mesh(g, m); o.frustumCulled = false; return o; };
    const below = mk(-1), sheet3 = mk(1); below.renderOrder = 1; sheet3.renderOrder = 3; scene.add(below, water, sheet3);

    /* 9:30: a line of light on the water, and the picked night's slot along the edge */
    const x0 = tx(OPEN - 0.5), e2 = D0 / 2 + 0.8;
    const door = lines(new Float32Array([x0, 0.02, -e2, x0, 0.02, e2]), new THREE.Color(0xBFF7EC), 2.2, { a: 0.95, solid: true }); door.mesh.renderOrder = 4; scene.add(door.mesh);
    const shore = lines(new Float32Array([tx(-1), 0.02, -e2, tx(-1), 0.02, e2, tx(T - 1), 0.02, -e2, tx(T - 1), 0.02, e2]), new THREE.Color(0x3f5a6b), 1.2, { a: 0.7 }); scene.add(shore.mesh);

    /* the sparks: where the day touched yesterday's close again */
    const sp = []; D.rope.forEach((_, i) => { const t = D.nights.t[off + i]; if (t >= 0) sp.push([tx(OPEN - 0.5 + (t + 0.5) / 6), zOf(rank[i]), i]); });
    const sg = new THREE.BufferGeometry(), spP = new Float32Array(sp.length * 3), spI = new Float32Array(sp.length); sp.forEach((s, j) => { spP.set([s[0], 0.03, s[1]], j * 3); spI[j] = s[2]; });
    sg.setAttribute('position', new THREE.BufferAttribute(spP, 3)); sg.setAttribute('aI', new THREE.BufferAttribute(spI, 1));
    const dpr = { value: 2 }, halo = ctx.glowTexture(64, 0.2);
    const sparks = new THREE.Points(sg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uLit: { value: litTex }, uD: dpr, uM: { value: halo }, uFar: far, uK: gain },
      vertexShader: `attribute float aI; uniform sampler2D uLit; uniform float uD; uniform float uFar; uniform float uK; varying float vA; void main(){ vec4 l = texture2D(uLit, vec2((aI + .5) / ${n.toFixed(1)}, .5)); vA = mix(.10, .8, l.x) * uK; vec4 p = viewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * p; gl_PointSize = uD * (3. + 3. * l.x + 6. * l.y) * uFar / -p.z; }`,
      fragmentShader: 'uniform sampler2D uM; varying float vA; void main(){ gl_FragColor = vec4(vec3(.75,1.,.95) * texture2D(uM, gl_PointCoord).r * vA, 1.); }' })); sparks.renderOrder = 5; sparks.frustumCulled = false; scene.add(sparks);

    const tags = [], mt = (h, p, key, c) => { const o = { el: tag(h, c || '#9FD8CC'), p, key }; tags.push(o); return o; };
    mt('9:30 AM', new THREE.Vector3(x0, 0, e2), true, '#BFF7EC'); mt("Yesterday's close", new THREE.Vector3(tx(-1), 0, e2), true); mt('4 PM', new THREE.Vector3(tx(T - 1), 0, e2), true);
    mt('Midnight', new THREE.Vector3(tx(11), 0, e2)); mt('Biggest gaps up', new THREE.Vector3(x0, y(150), -D0 / 2)); mt('Biggest gaps down', new THREE.Vector3(x0, y(-150), D0 / 2));
    const pick = { i: -1 }, nt = mt('<b></b> <i></i>', new THREE.Vector3(), true, '#FFFFFF'); nt.hide = true;
    const goal = new Float32Array(n * 2), cur = new Float32Array(n * 2).fill(0);
    const aim = (g0) => { const L = like(D.nights, g0), set = new Set(L); let best = -1, bd = 1e9; for (let i = 0; i < n; i++) { goal[i * 2] = set.has(off + i) ? 1 : 0; const q = Math.abs(D.nights.g[off + i] - g0 * 100) + (set.has(off + i) ? 0 : 1e6); if (q <= bd) { bd = q; best = i; } } mark(pick.lock ? pick.i : best); pick.lock = false; };
    const mark = (i) => { pick.i = i; for (let j = 0; j < n; j++) goal[j * 2 + 1] = j === i ? 1 : 0; const p = D.rope[i], gp = D.nights.g[off + i]; nt.el.querySelector('b').textContent = H.md(D.nights.d[i]); nt.el.querySelector('i').textContent = (gp < 0 ? 'down ' : 'up ') + (Math.abs(gp) / 100).toFixed(2) + ' day'; nt.w = null; nt.p.set(tx(OPEN - 0.5), y(p[OPEN - 1]) + 0.3, zOf(rank[i])); };
    S.paint = (g0) => { aim(g0); if (ctx.still) { cur.set(goal); flush(); ctx.redraw(); } };
    const flush = () => { const d = litTex.image.data; for (let i = 0; i < n; i++) { d[i * 4] = cur[i * 2]; d[i * 4 + 1] = cur[i * 2 + 1]; } litTex.needsUpdate = true; };
    aim(S.side * S.pts / D.typ_pts); if (S.last != null) mark(n - 1); cur.set(goal); flush();
    let calm = ctx.still; try { calm = calm || matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ } let t0 = 0;

    const B = {
      scene, camera: cam, target: new THREE.Vector3(0.6, 0.6, 0), tags,
      resize(w, h, r) { vp.value.set(w, h); dpr.value = r; gain.value = w < 900 ? 0.55 : 0.85; },
      picks: () => D.rope.map((p, i) => { const q = off + i, N = D.nights, gp = N.g[q]; return { p: new THREE.Vector3(x0, y(p[OPEN - 1]), zOf(rank[i])), title: H.md(N.d[i]) + ', ' + N.d[i].slice(0, 4), kick: 'One night', color: '#5FE3C8', i, gp,
        rows: [['Opened', (Math.abs(gp) / 100).toFixed(2) + ' of a usual day ' + (gp < 0 ? 'down' : 'up')], ['Back at the close', N.t[q] >= 0 ? 'yes, ' + clockAt(570 + N.t[q] * 5) : 'not by 4 PM'], ['9:30 to 4 PM', (N.c[q] < 0 ? 'down ' : 'up ') + (Math.abs(N.c[q]) / 100).toFixed(2) + ' of a usual day']] }; }),
      onPick(it) { if (it) { pick.i = it.i; pick.lock = true; S.set(it.gp / 100); } },
      update(t, dt) {
        far.value = cam.position.distanceTo(B.target);
        time.value = calm ? 0 : t; if (!calm && grow.value < 1.02) { if (!t0) t0 = t; }
        grow.value = calm ? 1.1 : H.smooth(0, 1, (t - (t0 || t)) / 2.2) * 1.1; sparks.material.visible = grow.value > 1; nt.hide = grow.value < 0.75;
        if (dt) { let mv = false; const q = 1 - Math.exp(-dt * 7); for (let i = 0; i < cur.length; i++) { const d = goal[i] - cur[i]; if (d) { cur[i] = Math.abs(d) < 0.004 ? goal[i] : cur[i] + d * q; mv = true; } } if (mv) flush(); }
      },
      dispose() { litTex.dispose(); halo.dispose(); },
    };
    return filmed(B, { hw: 16.6, hh: HY > 6 ? 14.5 : 11, dist: 62, redraw: ctx.redraw });
  },
};

if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
export default HUB;
