/* Data hub "Order river" (wave 12-26, lane d-river). The recorded order-flow days as one river (nq/hubs/river.json, tools/hubs/river_build.py):
 *   across   the running total of bought minus sold (right = buyers, left = sellers)
 *   height   the price of NQ, so a falling market is falling water; the rock's bands are 250 points each
 *   width    the day's volume     white water   a quarter hour that moved more than is usual for its time of day
 *   colour   which side pushed in that quarter hour
 * Where days were not recorded the river is cut. Days whose inside was not recorded run straight from their first to their last total. */
import { boot, json, put, oneLine, scrub, H, THREE } from './hubs.js?v=11';
import { GLSL, lines, filmed, noiseTile, NOISE } from './filmkit.js?v=5';

const FOV = 24, DAYZ = 4.4, NIGHT = 0.7, KX = 1 / 1500, KY = 1 / 170, Q = 26;
const day = (s) => H.md(s), sgn = (x) => (x > 0 ? '+' : x < 0 ? '−' : '') + H.int(Math.abs(x));
const move = (r) => Math.sign(r.c - r.o) * Math.round(Math.abs(r.c - r.o));
const wd = (s) => ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'][new Date(s + 'T12:00:00Z').getUTCDay()];
const calm = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
const S = { i: 0, set: null, paint: null, redraw: null, sc: null };

/** what a day did, in plain words */
export function words(r) {
  const mv = move(r), side = r.net > 0 ? 'Buyers' : 'Sellers', big = Math.abs(r.net) / r.vol;
  const push = big < 0.002 ? 'Buyers and sellers were even' : side + (big > 0.01 ? ' clearly' : ' slightly') + ' ahead (' + sgn(r.net) + ')';
  const did = Math.abs(mv) < 20 ? 'NQ ended flat' : 'NQ ' + (mv > 0 ? 'rose ' : 'fell ') + H.int(Math.abs(mv)) + ' points';
  const same = Math.abs(mv) < 20 || big < 0.002 ? '' : (mv > 0) === (r.net > 0) ? ', the same way' : ', the other way';
  return push + '. ' + did + same + (r.short ? ', in the part of the day that was recorded' : '') + '.';
}
const bar = (box, name, v, txt, o = {}) => {
  const d = document.createElement('div'); d.innerHTML = '<span></span><span class="dr-tr"><i></i></span><span></span>';
  d.children[0].textContent = name; d.children[2].textContent = txt; const t = d.children[1]; t.firstChild.style.width = v + '%'; if (o.c) t.style.setProperty('--dr-c', o.c);
  if (o.ci) { const e = document.createElement('em'); e.style.left = o.ci[0] + '%'; e.style.width = (o.ci[1] - o.ci[0]) + '%'; t.appendChild(e); }
  if (o.at != null) { const u = document.createElement('u'); u.style.left = o.at + '%'; t.appendChild(u); }
  box.appendChild(d);
};
const span = (m) => (m < 60 ? m + ' minutes' : m === 60 ? '1 hour' : m < 390 ? 'half the day' : 'the whole day');

function sheet(D) {
  const cv = document.getElementById('dayC'), g = cv.getContext('2d');
  const paint = () => {
    const r = D.days[S.i], W = cv.clientWidth, h = cv.clientHeight, k = Math.min(3, devicePixelRatio || 1); if (!W) return;
    const css = (n) => getComputedStyle(document.body).getPropertyValue(n).trim();
    cv.width = Math.round(W * k); cv.height = Math.round(h * k); g.setTransform(k, 0, 0, k, 0, 0);
    const top = 6, bot = h - 22, mid = (top + bot) / 2, X = (i) => i / Q * W;
    g.strokeStyle = css('--hub-hair2'); g.lineWidth = 1; g.beginPath(); g.moveTo(0, mid); g.lineTo(W, mid); g.stroke();
    const line = (v, c, w, dash) => { const m = Math.max(1, ...v.map(Math.abs)); g.strokeStyle = c; g.lineWidth = w; g.lineJoin = 'round'; g.setLineDash(dash || []); g.beginPath(); g.moveTo(0, mid); v.forEach((x, i) => g.lineTo(X(i + 1), mid - x / m * (bot - top) / 2)); g.stroke(); g.setLineDash([]); };
    line(r.px, css('--hub-ink'), 1.75);
    const flow = r.cum || Array.from({ length: Q }, (_, i) => r.net * (i + 1) / Q); line(flow, css(r.net >= 0 ? '--dr-buy' : '--dr-sell'), 2.5, r.cum ? null : [5, 5]);
    g.font = '500 13px Inter, system-ui, sans-serif'; g.fillStyle = css('--hub-dim'); g.textBaseline = 'alphabetic';
    g.textAlign = 'left'; g.fillText('9:30 AM', 0, h - 4); g.textAlign = 'center'; g.fillText('12:45 PM', W / 2, h - 4); g.textAlign = 'right'; g.fillText('4 PM', W, h - 4);
  };
  const show = () => {
    const r = D.days[S.i], mv = move(r);
    put('big', sgn(r.net)); put('asof', r.net >= 0 ? 'more bought, ' + day(r.d) : 'more sold, ' + day(r.d));
    put('net', sgn(r.net)); put('nq', sgn(mv) + ' pts'); put('vol', H.int(r.vol)); put('dayT', wd(r.d) + ', ' + day(r.d));
    put('dayLine', words(r) + (r.cum ? '' : ' Only the total of this day was recorded, so its line is drawn straight.') + (r.short ? ' A short holiday session or an unfinished recording.' : ''));
    oneLine(day(r.d) + ': ' + words(r).replace(/ \([^)]*\)/, ''));
    document.querySelector('.hub-river .hub-stats .c-a b').className = r.net >= 0 ? 'dr-buy' : 'dr-sell';
    paint(); if (S.paint) S.paint(S.i); if (S.redraw) S.redraw();
  };
  S.set = (i, quiet) => { S.i = H.clamp(i, 0, D.n - 1); if (S.sc && !quiet) S.sc.value(S.i); show(); };
  S.i = D.n - 1;
  S.sc = scrub({ label: 'Walk the days', n: D.n, value: D.n - 1, fmt: (i) => day(D.days[i].d), on: (i) => { if (S.stop) S.stop(i); S.set(i, true); } });
  { const b = document.querySelector('.hub-scrub-b'); if (b) b.remove(); }                              // the raft is the play button here
  new ResizeObserver(paint).observe(cv); new MutationObserver(paint).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  show();
}

const HUB = {
  id: 'river', still: 6, bloom: { strength: 0.4, radius: 0.6, threshold: 0.6 },
  orbit: { yaw: innerWidth < 900 ? -0.24 : -0.36, pitch: innerWidth < 900 ? 0.42 : 0.62, dist: 420, minPitch: 0.06, maxPitch: 1.45, minDist: 90, maxDist: 720, drift: 0.07 },
  data: () => json('../../nq/hubs/river.json').catch(() => { document.body.classList.add('dr-nodata'); throw new Error('the nightly file has not reached this phone yet'); }),

  text(D) {
    put('span', D.n + ' days, ' + day(D.from) + ' to ' + day(D.to));
    const a = D.same[0], z = D.day, sm = document.getElementById('same'), nx = document.getElementById('next');
    put('sameLine', 'Inside 5 minutes yes: price went the way of the push ' + a.same + ' times in 100. Over a whole day no: on ' + z.same + ' of ' + z.n + ' days, about what a coin gives.');
    for (const s of D.same) bar(sm, s.min < 390 ? span(s.min) : 'the day', s.min < 390 ? s.same : Math.round(100 * z.same / z.n), (s.min < 390 ? s.same : Math.round(100 * z.same / z.n)) + '%', { ci: s.min < 390 ? s.ci : z.ci, at: 50 });
    put('sameN', 'The upright mark is a coin toss (50%), the thin line the likely range. ' + H.int(a.n) + ' five-minute pieces on ' + D.basis.n + ' days (' + day(D.basis.from) + ' to ' + day(D.basis.to) + '), ' + z.n + ' full days for the last bar.');
    const n15 = D.same.find((s) => s.min === 15).next, nd = D.nextDay;
    put('nextLine', 'No. The next 15 minutes went the same way ' + n15.same + '% of the time, and after the strongest pushes ' + n15.big + '%. The next day: ' + nd.same + ' of ' + nd.n + '. If anything price eases back a little, too little to trade.');
    for (const s of D.same) if (s.next) bar(nx, 'next ' + (s.min < 60 ? s.min + ' min' : 'hour'), s.next.same, s.next.same + '%', { ci: s.next.ci, at: 50 });
    put('nextN', 'How often the next piece went the way of the push before it. ' + H.int(n15.n) + ' pairs of 15 minutes; the strongest 10% are ' + n15.bigN + '. Four sizes tested, so one odd number is expected by luck.');
    const odd = D.days.map((r, i) => ({ r, i })).filter((x) => !x.r.short && x.r.net * (x.r.c - x.r.o) < 0).sort((p, q) => Math.abs(q.r.net) / q.r.vol * Math.abs(q.r.c - q.r.o) - Math.abs(p.r.net) / p.r.vol * Math.abs(p.r.c - p.r.o)).slice(0, 4);
    const box = document.getElementById('odd');
    for (const { r, i } of odd) { const b = document.createElement('button'); b.type = 'button'; b.innerHTML = '<b></b><span></span>'; b.firstChild.textContent = day(r.d); b.lastChild.textContent = sgn(r.net) + ' net, NQ ' + sgn(move(r)); b.addEventListener('click', () => { if (S.stop) S.stop(i); S.set(i); }); box.appendChild(b); }
    const gone = D.miss.reduce((s, m) => s + m.n, 0);
    put('cant', 'Who was buying, or why. ' + D.n + ' days is a small sample from one stretch of market. ' + gone + ' trading days in between were not recorded and are left out, never guessed; ' + (D.n - D.shaped) + ' days have only their total.');
    put('src', 'Source: ' + D.source + '. ' + D.notes.join(' ') + ' Built ' + D.made.slice(0, 10) + '.');
    sheet(D);
  },

  build(ctx, D) {
    const { lite, tag, renderer } = ctx, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(FOV, 1, 0.1, 2400), R = D.days, time = { value: 0 }, selU = { value: new THREE.Vector2(-9, -8) };
    const mid = (Math.max(...R.map((r) => r.o)) + Math.min(...R.map((r) => r.c))) / 2;

    /* the course: one point every 15 minutes, a short night between days, a cut where days are missing */
    const pcs = [[]], where = []; let run = 0, z = 0;
    R.forEach((r, i) => {
      const cut = i && D.miss.some((m) => m.before === r.d && m.n > 3); if (cut) { pcs.push([]); z += 9; }
      const pc = pcs[pcs.length - 1]; if (!cut && i) z += NIGHT; else pc.push({ x: run, y: r.o, z, d: i, net: 0, fast: 0, vol: r.vol });
      const z0 = z; let was = 0;
      for (let k = 0; k < Q; k++) { const c = r.cum ? r.cum[k] : r.net * (k + 1) / Q; z = z0 + DAYZ * (k + 1) / Q; pc.push({ x: run + c, y: r.o + r.px[k], z, d: i, net: (c - was) / r.vol * Q, fast: r.fast[k], vol: r.vol, k }); was = c; }
      run += r.net; where.push({ z0, z1: z });
    });
    const LZ = z, xs = pcs.flat().map((p) => p.x), xm = (Math.min(...xs) + Math.max(...xs)) / 2;
    const smooth = (a, s) => a.map((_, i) => { let q = 0, w = 0; for (let j = -Math.ceil(3 * s); j <= 3 * s; j++) { const t = Math.exp(-j * j / (2 * s * s)), u = a[H.clamp(i + j, 0, a.length - 1)]; q += t * u; w += t; } return q / w; });
    const dens = lite ? 1 : 2;
    const course = pcs.map((pc) => {
      const X = smooth(pc.map((p) => (p.x - xm) * KX), 5), Y = smooth(pc.map((p) => (p.y - mid) * KY), 3.2), V = smooth(pc.map((p) => p.vol), 8), N0 = smooth(pc.map((p) => p.net), 3), F = smooth(pc.map((p) => p.fast), 2), n = (pc.length - 1) * dens + 1, C = [];
      const at = (a, u) => { const i = Math.min(pc.length - 2, Math.floor(u)), f = u - i, p0 = a[Math.max(0, i - 1)], p1 = a[i], p2 = a[i + 1], p3 = a[Math.min(pc.length - 1, i + 2)]; return .5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f * f * f); };
      const Z = pc.map((p) => p.z - LZ / 2);
      for (let i = 0; i < n; i++) { const u = i / dens; C.push({ x: at(X, u), y: at(Y, u), z: at(Z, u), w: 1.7 + 2.5 * Math.min(1.6, at(V, u) / 5.2e5), net: at(N0, u), fast: at(F, u), d: pc[Math.min(pc.length - 1, Math.round(u))].d }); }
      let s = 0; C.forEach((c, i) => { const a = C[Math.max(0, i - 1)], b = C[Math.min(n - 1, i + 1)], tx = b.x - a.x, tz = b.z - a.z, L = Math.hypot(tx, tz) || 1; c.bx = -tz / L; c.bz = tx / L; c.tx = tx / L; c.tz = tz / L; c.slope = (b.y - a.y) / L; if (i) s += Math.hypot(c.x - C[i - 1].x, c.y - C[i - 1].y, c.z - C[i - 1].z); c.s = s; });
      { const sp = smooth(C.map((c) => 1.2 + 1.3 * H.clamp(c.fast - 0.6, 0, 3) + 2.6 * Math.min(2.5, Math.abs(c.slope))), 4 * dens); let q = 0; C.forEach((c, i) => { if (i) q += (c.s - C[i - 1].s) / sp[i]; c.tau = q; }); }      // the time the water needs to get here: fast water = far in little time
      const m = smooth(C.map((c) => c.bx), 3 * dens), k = smooth(C.map((c) => c.bz), 3 * dens); C.forEach((c, i) => { const L = Math.hypot(m[i], k[i]) || 1; c.bx = m[i] / L; c.bz = k[i] / L; c.tx = c.bz; c.tz = -c.bx; });
      return C;
    });

    /* one cross-section swept along the course -> a mesh. prof(c, i, C) gives [[side, up], ...] */
    const sweep = (prof, attr) => {
      const P = [], A = [], I = [];
      for (const C of course) {
        const base = P.length / 3; let m = 0;
        C.forEach((c, i) => { const q = prof(c, i, C); m = q.length; for (let j = 0; j < m; j++) { P.push(c.x + c.bx * q[j][0], c.y + q[j][1], c.z + c.bz * q[j][0]); A.push(...attr(c, j, m, q[j])); } });
        for (let i = 0; i < C.length - 1; i++) for (let j = 0; j < m - 1; j++) { const a = base + i * m + j; I.push(a, a + 1, a + m, a + 1, a + m + 1, a + m); }
      }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('aD', new THREE.Float32BufferAttribute(A, 4)); g.setIndex(I); g.computeVertexNormals(); return g;
    };
    const nt = { value: noiseTile(renderer) };
    const VERT = 'attribute vec4 aD; varying vec4 vD; varying vec3 vW; varying vec3 vN; #ifdef WATER\nattribute vec4 aE; varying vec4 vE;\n#endif\nvoid main(){ vD = aD; vN = normal; vW = position;\n#ifdef WATER\nvE = aE;\n#endif\ngl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }'.replace('varying vec3 vN; #ifdef', 'varying vec3 vN;\n#ifdef');
    const FOG = 'vec3 fog(vec3 c, vec3 w){ return c * mix(.30, 1., smoothstep(-150., 60., w.z)); }\n';

    /* the water */
    const W = 9, wg = sweep((c) => Array.from({ length: W }, (_, j) => { const v = j / (W - 1) * 2 - 1; return [v * c.w, -0.05 * v * v]; }), (c, j) => [c.s, j / (W - 1) * 2 - 1, c.d, c.net]);
    { const E = []; for (const C of course) for (const c of C) for (let j = 0; j < W; j++) E.push(c.fast, c.slope, c.w, c.tau); wg.setAttribute('aE', new THREE.Float32BufferAttribute(E, 4)); }
    const water = new THREE.Mesh(wg, new THREE.ShaderMaterial({ defines: { WATER: 1 }, side: THREE.DoubleSide, uniforms: { uT: time, uNt: nt, uSel: selU }, vertexShader: VERT,
      fragmentShader: GLSL + NOISE + FOG + `uniform float uT; uniform vec2 uSel; varying vec4 vD; varying vec4 vE; varying vec3 vW; varying vec3 vN;
        void main(){ vec3 n0 = normalize(vN); if (n0.y < 0.) n0 = -n0; vec3 V = normalize(cameraPosition - vW); float far = smoothstep(90., 380., length(cameraPosition - vW));
          float rough = clamp((vE.x - 1.15) * .55, 0., 1.), fall = smoothstep(.7, 2.6, abs(vE.y));
          float side = vD.y * vE.z; vec4 a0 = nt(vec2(side * .5, vE.w * .3 - uT * .3)); vec2 p = vec2(side * 1.25, vE.w * .62 - uT * .62), p2 = vec2(side * 2.9 + 3. + a0.r * .6, vE.w * 1.5 - uT * 1.5);
          vec4 a = nt(p), b = nt(p2); vec3 T = normalize(vec3(-n0.x, 0., n0.z) + 1e-4), n = normalize(n0 + vec3(a.g + .5 * b.g, 0., a.b + .5 * b.b) * (.05 + .16 * rough) * (1. - .8 * far));
          float nv = max(dot(n, V), 0.), k = clamp(vD.w * 26., -1., 1.);
          vec3 buy = vec3(.0,.40,.36), sell = vec3(.86,.075,.0), deep = mix(vec3(.02,.07,.13), mix(sell, buy, smoothstep(-.35, .35, k)), .45 + .55 * abs(k));
          vec3 c = deep * (.10 + .55 * a.r * a.r) + deep * (a.a * .7 + b.a * .35) + studio(reflect(-V, n), deep, .18) * (.015 + .30 * pow(1. - nv, 4.));
          float w = b.r * .7 + a.r * .5, fr = max(rough, fall), foam = smoothstep(.98 - .62 * fr - .3 * far, 1.12 - .5 * fr + .3 * far, w + .13 * smoothstep(.72, 1., abs(vD.y)));
          c = mix(c, mix(vec3(.55,.63,.66), deep * 1.6, .35), foam * (.10 + .62 * fr));
          c += deep * .5 * smoothstep(.86, 1., abs(vD.y));
          float on = step(abs(vD.z - uSel.x), .5); c *= mix(1., 1.6, on * uSel.y);
          gl_FragColor = vec4(film(fog(c, vW)), 1.); }` }));

    /* the rock the river cuts through: bands of 250 points, the broken underside hangs in the dark */
    const noise = (i, k) => { const x = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return x - Math.floor(x); };
    const soft = (i, k, s) => { const a = Math.floor(i / s), f = i / s - a, u = f * f * (3 - 2 * f); return noise(a, k) * (1 - u) + noise(a + 1, k) * u; };
    const rock = new THREE.Mesh(sweep((c, i, C) => {
      const end = Math.min(1, Math.min(i, C.length - 1 - i) / (10 * dens)), e = 0.35 + 0.65 * end, l = 0.5 + 1.1 * soft(i, 1, 6 * dens), r = 0.5 + 1.1 * soft(i, 2, 6 * dens), dp = (4 + 6 * soft(i, 3, 9 * dens) + 1.6 * soft(i, 4, 2 * dens)) * e, u1 = .16 + .34 * soft(i, 5, 3 * dens), u2 = .16 + .34 * soft(i, 6, 3 * dens);
      return [[-c.w * .15, -dp], [-c.w * .75, -dp * .72], [-c.w - l * .72, -dp * .34], [-c.w - l, -.3], [-c.w - l * .85, u1], [-c.w - .12, u1 * .7], [-c.w + .02, -.12], [c.w - .02, -.12], [c.w + .12, u2 * .7], [c.w + r * .85, u2], [c.w + r, -.3], [c.w + r * .72, -dp * .34], [c.w * .75, -dp * .72], [c.w * .15, -dp]];
    }, (c, j, m, q) => [c.s, q[1], c.d, c.net]), new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { uNt: nt, uSel: selU, uMid: { value: mid } }, vertexShader: VERT,
      fragmentShader: GLSL + NOISE + FOG + `uniform vec2 uSel; uniform float uMid; varying vec4 vD; varying vec3 vW; varying vec3 vN;
        void main(){ vec3 n = normalize(cross(dFdx(vW), dFdy(vW))), V = normalize(cameraPosition - vW); if (dot(n, V) < 0.) n = -n;
          vec4 a = nt(vec2(vD.x * .7, vW.y * 2.6)), b = nt(vec2(vD.x * 2.3 + 4., vW.y * 1.1)); n = normalize(n + vec3(a.g, b.g, a.b) * .22);
          float pr = (vW.y * 170. + uMid) / 250., e = fwidth(pr) * 1.4, band = 1. - smoothstep(e * .5, e, abs(fract(pr + .5) - .5)), lay = .7 + .3 * step(.5, fract(pr * .5));
          vec3 col = mix(vec3(.050,.058,.072), vec3(.115,.120,.135), a.r) * lay;
          float key = max(dot(n, vec3(-.45,.80,.40)), 0.), rim = pow(1. - max(dot(n, V), 0.), 3.) * max(dot(n, vec3(.7,.1,-.6)), 0.);
          vec3 glow = mix(vec3(.62,.09,.02), vec3(.02,.36,.32), smoothstep(-.014, .014, vD.w));
          vec3 c = col * (.10 + 1.15 * key) + vec3(.3,.5,.7) * rim * .35 + glow * .05 * smoothstep(-.6, .3, vD.y) + vec3(.35,.5,.6) * band * .10;
          c *= mix(1., 1.7, step(abs(vD.z - uSel.x), .5) * uSel.y);
          gl_FragColor = vec4(film(fog(c, vW)), 1.); }` }));
    scene.add(rock, water);

    /* where the water leaves the rock: over the edge, into the dark */
    const endFall = (c, dir, far) => {
      const n = 26, m = 9, P = [], U = [], I = [];
      for (let i = 0; i <= n; i++) for (let j = 0; j < m; j++) { const t = i / n * far, v = j / (m - 1) * 2 - 1, out = 1.5 * t * dir; P.push(c.x + c.bx * v * c.w + c.tx * out, c.y - 3.6 * t * t, c.z + c.bz * v * c.w + c.tz * out); U.push(t, v); }
      for (let i = 0; i < n; i++) for (let j = 0; j < m - 1; j++) { const a = i * m + j; I.push(a, a + 1, a + m, a + 1, a + m + 1, a + m); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I);
      const s = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uT: time, uNt: nt, uC: { value: new THREE.Color(...(c.net > 0 ? [.05, .5, .45] : [.8, .22, .1])) }, uF: { value: far } },
        vertexShader: 'varying vec2 vUv; varying vec3 vW; void main(){ vUv = uv; vW = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
        fragmentShader: GLSL + NOISE + FOG + 'uniform float uT; uniform float uF; uniform vec3 uC; varying vec2 vUv; varying vec3 vW; void main(){ vec4 a = nt(vec2(vUv.y * 2.6, vUv.x * .9 - uT * .9)); float f = 1. - vUv.x / uF; vec3 c = uC * .5 + vec3(.7,.8,.84) * smoothstep(.42, .75, a.r) * .7; gl_FragColor = vec4(film(fog(c, vW)), f * f * smoothstep(1.05, .7, abs(vUv.y)) * (.35 + .65 * a.r)); }' }));
      scene.add(s);
    };
    course.forEach((C, i) => { const c = C[C.length - 1]; endFall(c, 1, i === course.length - 1 ? 2.3 : 1.6); });

    /* spray over the white water: more of it where the quarter hour was faster */
    { const rnd = H.rng(1226), pts = [], hot = course.flat().filter((c) => c.fast > 1.35 || Math.abs(c.slope) > 1.2), NP = lite ? 900 : 2600, w = hot.map((c) => Math.max(0, c.fast - 1.2) + Math.min(3, Math.abs(c.slope)) * .5), sum = w.reduce((a, b) => a + b, 0) || 1;
      hot.forEach((c, i) => { for (let k = Math.round(NP * w[i] / sum); k > 0; k--) { const v = rnd() * 2 - 1, l = rnd() - .5; pts.push(c.x + c.bx * v * c.w + c.tx * l, c.y + .05 + c.slope * l, c.z + c.bz * v * c.w + c.tz * l, rnd()); } });
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts.filter((_, i) => i % 4 < 3), 3)); g.setAttribute('aR', new THREE.Float32BufferAttribute(pts.filter((_, i) => i % 4 === 3), 1));
      const m = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uT: time, uP: { value: 1 } }, vertexShader: 'attribute float aR; uniform float uT; uniform float uP; varying float vA; void main(){ float t = fract(aR * 7.3 + uT * (.35 + .4 * aR)); vec3 p = position + vec3(sin(aR * 90.) * .5 * t, (.4 + 1.3 * aR) * (t - t * t * .75), cos(aR * 70.) * .5 * t + t * .6); vec4 v = viewMatrix * vec4(p, 1.); vA = (1. - t) * smoothstep(0., .1, t) * mix(.35, 1., smoothstep(500., 90., -v.z)); gl_PointSize = clamp(uP * (.05 + .16 * t) / -v.z, 1., 40.); gl_Position = projectionMatrix * v; }',
        fragmentShader: 'varying float vA; void main(){ float d = length(gl_PointCoord - .5) * 2.; gl_FragColor = vec4(vec3(.80,.88,.90), vA * .34 * smoothstep(1., .1, d)); }' }));
      m.frustumCulled = false; m.renderOrder = 4; scene.add(m); S.spray = m.material.uniforms.uP; }

    /* the still floor below: the line where bought = sold, a rung every 10,000 contracts */
    const low = Math.min(...course.flat().map((c) => c.y)) - 12, zero = -xm * KX, seg = [], col = [], push = (x0, z0, x1, z1, c) => { seg.push(x0, low, z0, x1, low, z1); col.push(...c, ...c); };
    for (let q = -7; q <= 4; q++) { const x = zero + q * 1e4 * KX, c = q === 0 ? [.30, .34, .38] : q > 0 ? [.016, .062, .058] : [.085, .03, .02]; if (x > (Math.min(...xs) - xm) * KX - 12 && x < (Math.max(...xs) - xm) * KX + 12) push(x, -LZ / 2 - 6, x, LZ / 2 + 6, c); }
    const floor = lines(new Float32Array(seg), new Float32Array(col), 1.6, { a: 1 }); scene.add(floor.mesh);
    const shade = []; course.forEach((C) => { for (let i = 0; i < C.length - 2; i += 2) shade.push(C[i].x, low, C[i].z, C[i + 2].x, low, C[i + 2].z); });
    const drop = lines(new Float32Array(shade), new THREE.Color(0x141b22), 3, { a: 1, solid: true }); scene.add(drop.mesh);

    /* the picked day */
    const flat = course.flat(), mids = R.map((r, i) => { const a = flat.filter((c) => c.d === i); return a[Math.floor(a.length * 0.6)]; });
    const pin = lines(new Float32Array(6), new THREE.Color(0xffffff), 2, { a: .9 }); scene.add(pin.mesh);
    const tags = [], mk = (html, p, key, c) => { const g = { el: tag(html, c || '#9FB4C4'), p, key }; tags.push(g); return g; };
    const phone = innerWidth < 900, pinH = phone ? 9 : 5;   // on a phone the last days sit by the round buttons: their label goes higher and to the left
    const sTag = mk('<b></b> <i></i>', new THREE.Vector3(), true, '#FFFFFF');
    if (!phone) { mk('sellers', new THREE.Vector3(zero - 16, low, LZ / 2 - 4), false, '#FF8A66'); mk('buyers', new THREE.Vector3(zero + 9, low, LZ / 2 - 4), false, '#45D9C8'); mk('even', new THREE.Vector3(zero, low, LZ / 2 + 4), false); }
    { let m0 = ''; R.forEach((r, i) => { const m = r.d.slice(5, 7); if (m !== m0) { m0 = m; const c = mids[i]; mk(H.MON[+m - 1] + ' · NQ ' + H.int(r.o), new THREE.Vector3(c.x + c.bx * (c.w + 1.5), c.y + .6, c.z), false); } }); }
    const worst = R.map((r, i) => ({ i, v: move(r) })).sort((a, b) => a.v - b.v)[0]; mk('<b>' + day(R[worst.i].d) + '</b> <i>NQ ' + sgn(worst.v) + '</i>', new THREE.Vector3(mids[worst.i].x, mids[worst.i].y + 1.2, mids[worst.i].z), true, '#FF8A66');
    D.miss.filter((m) => m.n > 3).forEach((m) => { const i = R.findIndex((r) => r.d === m.before), a = mids[i - 1], b = mids[i]; mk(m.n + ' days not recorded', new THREE.Vector3((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2), false); });

    /* the raft: the camera on the water, a day every 1.1 seconds, slower through the falls */
    let riding = false, ru = 0; const lead = 26 * dens, order = flat;
    const rb = document.createElement('button'); rb.type = 'button'; rb.className = 'dr-go'; rb.textContent = 'Float down'; rb.hidden = calm() || ctx.still; document.querySelector('.hub-sheet').appendChild(rb);
    const halt = () => { riding = false; rb.textContent = 'Float down'; document.body.classList.remove('is-riding'); };
    S.stop = (i) => { if (riding) { const k = order.findIndex((c) => c.d === i); if (k >= 0) ru = k; } };
    rb.addEventListener('click', () => { if (riding) { halt(); return; } riding = true; ru = S.i >= D.n - 2 ? 0 : Math.max(0, order.findIndex((c) => c.d === S.i)); rb.textContent = 'Stop'; document.body.classList.add('is-riding'); });
    const P = new THREE.Vector3(), A = new THREE.Vector3(), P1 = new THREE.Vector3(), A1 = new THREE.Vector3(), P0 = new THREE.Vector3(), Q0 = new THREE.Quaternion(), mtx = new THREE.Matrix4(), up = new THREE.Vector3(0, 1, 0); let k = 0, fresh = true;
    const avg = (u, h, o, f) => { let y = 0, x = 0, z1 = 0, w = 0; for (let j = -8; j <= 8; j += 2) { const c = order[H.clamp(Math.round(u + j * dens * .7), 0, order.length - 1)]; x += c.x; y += c.y; z1 += c.z; w++; } return o.set(x / w, y / w + h, z1 / w); };

    S.redraw = ctx.redraw;
    S.paint = (i) => {
      const c = mids[i], a = pin.g.attributes.iA.data; a.array.set([c.x, c.y + .1, c.z, c.x, c.y + pinH, c.z]); a.needsUpdate = true;
      sTag.p.set(c.x, c.y + pinH + .6, c.z); sTag.el.classList.toggle('is-r', phone && i > R.length * .7); sTag.el.querySelector('b').textContent = day(R[i].d); sTag.el.querySelector('i').textContent = sgn(R[i].net); sTag.w = null;
      sTag.el.style.setProperty('--tag-c', R[i].net >= 0 ? '#45D9C8' : '#FF8A66'); selU.value.set(i, 1);
    };
    S.paint(S.i);
    const ys = flat.map((c) => c.y), ty = (Math.min(...ys) + Math.max(...ys)) / 2;
    const B = {
      scene, camera: cam, target: new THREE.Vector3(-3, ty - 6, 34), tags,
      picks: () => R.map((r, i) => ({ p: new THREE.Vector3(mids[i].x, mids[i].y, mids[i].z), title: wd(r.d) + ', ' + day(r.d), kick: r.net >= 0 ? 'More bought' : 'More sold', color: r.net >= 0 ? '#45D9C8' : '#FF8A66', i,
        rows: [['Bought minus sold', sgn(r.net)], ['Traded', H.int(r.vol)], ['NQ', sgn(move(r)) + ' points'], ['Fastest 15 min', Math.max(...r.fast).toFixed(1) + 'x its usual']], note: words(r) })),
      onPick(it) { if (it) S.set(it.i); },
      resize(w, h, dpr) { if (S.spray) S.spray.value = h * dpr * 1.6; },
      update(t, dt) {
        time.value = t;
        if (riding) { const c = order[Math.floor(ru)]; ru += dt * 22 * dens / (1 + .5 * Math.min(3, Math.abs(c.slope))); if (ru >= order.length - 4) { halt(); } else if (c.d !== S.i) S.set(c.d); }
        k += ((riding ? 1 : 0) - k) * Math.min(1, dt * 2.4); if (Math.abs((riding ? 1 : 0) - k) < .002) k = riding ? 1 : 0;
        for (const g of tags) g.hide = k > .3 && g !== sTag; if (k > .3) sTag.hide = true; else sTag.hide = false; pin.mesh.visible = k < .4;
        selU.value.y = 1 - k;
        if (k > 0) {
          avg(ru, 3.4, P1); avg(ru + lead, .4, A1); if (fresh) { P.copy(P1); A.copy(A1); fresh = false; } else { const e = Math.min(1, dt * 3); P.lerp(P1, e); A.lerp(A1, e); }
          mtx.lookAt(P, A, up); Q0.setFromRotationMatrix(mtx); P0.copy(cam.position); const e = k * k * (3 - 2 * k); cam.position.lerpVectors(P0, P, e); cam.quaternion.slerp(Q0, e);
          const fv = FOV + (64 - FOV) * e; if (cam.fov !== fv) { cam.fov = fv; cam.updateProjectionMatrix(); }
        } else { fresh = true; if (cam.fov !== FOV) { cam.fov = FOV; cam.updateProjectionMatrix(); } }
      },
    };
    return filmed(B, { hw: 38, hh: innerWidth < 900 ? 63 : 78, dist: 420, redraw: ctx.redraw });
  },
};

if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
export default HUB;
