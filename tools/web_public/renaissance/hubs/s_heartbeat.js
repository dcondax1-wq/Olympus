/* Data hub "NQ heartbeat" (wave 12-26, lane d-heart). One CME day as an artery bent into a clock: at each of the 1,380 minutes the core's
 * radius IS the usual high-minus-low of that minute and the glass is the size 1 minute in 10 beats (nq/hubs/nqbeat.json, one scale for
 * both). The cells between them run at the pace of that minute, so they crowd at night and shoot through 9:30. The thin rings inside are the
 * same day measured in each year since 2021. "Ride" takes the camera through the artery. No price is shown: only how far a minute goes. */
import { boot, json, put, oneLine, scrub, H, THREE } from './hubs.js?v=11';
import { GLSL, lines, segs, filmed } from './filmkit.js?v=5';

const N = 1380, R = 40, PT = 0.115, TAU = Math.PI * 2, OPEN = 930, CLOSE = 1320;
const phi = (s) => TAU * (1125 - s) / 1440;                                     // the regular session faces the camera
const clock = (m) => { const t = (Math.round(m) + 1080) % 1440, h = Math.floor(t / 60); return ((h + 11) % 12 + 1) + ':' + String(t % 60).padStart(2, '0') + (t < 720 ? ' AM' : ' PM'); };
const f1 = (x) => (x >= 20 ? H.int(x) : H.pts(x, 1));
const still = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };

/** which session minute it is in New York now, or null while the market is closed */
export function nowMinute(d = new Date()) {
  const o = {}; for (const p of new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', weekday: 'short', hour: '2-digit', minute: '2-digit' }).formatToParts(d)) o[p.type] = p.value;
  const m = ((+o.hour % 24) * 60 + (+o.minute) + 360) % 1440, eve = +o.hour >= 18;
  if (m >= N) return null;
  if (o.weekday === 'Sat' || (o.weekday === 'Sun' && !eve) || (o.weekday === 'Fri' && eve)) return null;
  return m;
}
/** the share of this minute's past sizes that were smaller than x points (0..100), straight lines between the stored percent points */
export function rank(D, m, x) {
  const v = D.q.map((r) => r[m] / 4 * D.late), q = D.qs; if (x <= 0) return 0;
  if (x < v[0]) return q[0] * x / v[0];
  for (let i = 1; i < v.length; i++) if (x < v[i]) return q[i - 1] + (q[i] - q[i - 1]) * (x - v[i - 1]) / Math.max(1e-6, v[i] - v[i - 1]);
  return 99.5;
}
/** the 10-minute start that covers minute m, and how often (of 100) price goes x points against you within horizon h of it; null near the close */
export const slotOf = (D, m) => Math.floor(m / D.stops.step);
export function touched(D, h, m, x) {
  const q = D.stops.q[h][slotOf(D, m)], p = D.stops.qs; if (!q) return null; const v = q.map((y) => y / 4 * D.late);
  if (x <= v[0]) return 100 - p[0] * Math.max(0, x) / Math.max(1e-6, v[0]);
  for (let i = 1; i < v.length; i++) if (x < v[i]) return 100 - (p[i - 1] + (p[i] - p[i - 1]) * (x - v[i - 1]) / Math.max(1e-6, v[i] - v[i - 1]));
  return 0.5;
}
export function verdict(p) {
  if (p >= 99) return ['Extreme', 'bigger than 99 in 100'];
  const n = Math.round(p); if (n > 44 && n < 56) return ['Normal', 'about the usual size'];
  return [p >= 90 ? 'Very fast' : p >= 75 ? 'Fast' : p > 25 ? 'Normal' : p > 10 ? 'Slow' : 'Very slow', p >= 50 ? 'bigger than ' + n + ' in 100' : 'smaller than ' + (100 - n) + ' in 100'];
}

const RAMP = `vec3 heat(float p){ vec3 a = vec3(.05,.12,.60), b = vec3(.36,.03,.42), c = vec3(.95,.015,.07), d = vec3(1.,.36,.24);
  return p < .22 ? mix(a, b, p / .22) : p < .42 ? mix(b, c, (p - .22) / .20) : mix(c, d, clamp((p - .55) / .45, 0., 1.)); }\n`;
const heatOf = (pts) => H.clamp(Math.log(pts / 5) / Math.log(58 / 5), 0, 1);        // 5 points = cold, 58 = white hot

const S = { sel: OPEN, my: 0, own: false, set: null };

/** everything in the sheet: it needs the numbers only, so it works on a phone that cannot draw the 3D view */
function sheet(D) {
    const med = D.q[2].map((x) => x / 4), p90 = D.q[4].map((x) => x / 4), norm = (m) => med[m] * D.late;
    const cv = document.getElementById('ecg'), g2 = cv.getContext('2d'), inp = document.getElementById('mv'), vb = document.getElementById('verdict');
    const css = (n) => getComputedStyle(document.body).getPropertyValue(n).trim();
    const strip = () => {
      const r = Math.min(3, devicePixelRatio || 1), W = cv.clientWidth, h = cv.clientHeight; if (!W) return;
      cv.width = Math.round(W * r); cv.height = Math.round(h * r); g2.setTransform(r, 0, 0, r, 0, 0);
      const span = W > 520 ? 91 : 61, half = span >> 1, bw = W / span, base = h - 20, ink = css('--hub-ink'), dim = css('--hub-dim'), acc = css('--dh-acc'), m0 = S.sel - half;
      let top = 0; for (let i = 0; i < span; i++) { const m = m0 + i; if (m >= 0 && m < N) top = Math.max(top, p90[m] * D.late); }
      top = Math.max(top, Math.min(S.my, top * 1.6)) * 1.04; const y = (v) => base - (base - 2) * Math.min(1, v / top);
      for (let i = 0; i < span; i++) {
        const m = m0 + i, x = i * bw; if (m < 0 || m >= N) continue;
        const on = m === S.sel; g2.fillStyle = on ? ink : acc;
        g2.globalAlpha = on ? 0.35 : 0.2; g2.fillRect(x + 0.75, y(p90[m] * D.late), bw - 1.5, base - y(p90[m] * D.late));
        g2.globalAlpha = on ? 1 : 0.85; g2.fillRect(x + 0.75, y(norm(m)), bw - 1.5, base - y(norm(m)));
      }
      g2.globalAlpha = 1; g2.strokeStyle = ink; g2.setLineDash([4, 4]); g2.lineWidth = 1.5; g2.beginPath(); g2.moveTo(0, y(S.my)); g2.lineTo(W, y(S.my)); g2.stroke(); g2.setLineDash([]);
      g2.font = '500 13px Inter, system-ui, sans-serif'; g2.textBaseline = 'alphabetic'; g2.fillStyle = dim;
      const L = clock(Math.max(0, m0)), Rr = clock(Math.min(N - 1, m0 + span - 1)); g2.textAlign = 'left'; g2.fillText(L, 0, h - 4); g2.textAlign = 'right'; g2.fillText(Rr, W, h - 4);
      g2.textAlign = 'center'; g2.fillStyle = ink; g2.font = '600 13px Inter, system-ui, sans-serif'; g2.fillText(clock(S.sel), W / 2, h - 4);
    };
    const check = () => { const p = rank(D, S.sel, S.my), v = verdict(p); vb.children[0].textContent = v[0]; vb.children[1].textContent = v[1]; strip(); };
    const setMy = (x, write) => { S.my = H.clamp(x, 0, 999); if (write !== false) inp.value = String(+S.my.toFixed(S.my < 10 ? 1 : 0)); check(); };
    let slow = 0, sc = null; { let a = 0; for (let i = 0; i < 30; i++) a += med[D.slow.m + i]; slow = a / 30 * D.late; }
    const st = { x: 40 }, si = document.getElementById('st'), sb = document.getElementById('stop'), su = document.getElementById('stUsd');
    for (const k of D.stops.hz) { const d = document.createElement('div'); d.innerHTML = '<span></span><span class="dh-tr"><i></i></span><span></span>'; d.children[0].textContent = 'in ' + k + ' min'; sb.appendChild(d); }
    const stopShow = () => {
      const m0 = slotOf(D, S.sel) * D.stops.step; let k15 = null;
      D.stops.hz.forEach((k, h) => { const p = touched(D, h, S.sel, st.x), d = sb.children[h]; if (k === 15) k15 = p; d.querySelector('i').style.width = (p == null ? 0 : p) + '%'; d.children[2].textContent = p == null ? 'past the close' : Math.round(p) + '% hit'; });
      su.children[0].textContent = '$' + H.int(st.x * 2); su.children[1].textContent = 'on one micro';
      const q = D.stops.q[1][slotOf(D, S.sel)];
      put('stopLine', q ? 'From ' + clock(m0) + ', normal noise alone goes ' + f1(q[D.stops.qs.indexOf(50)] / 4 * D.late) + ' points against you within 15 minutes on half of all tries, and ' + f1(q[D.stops.qs.indexOf(80)] / 4 * D.late) + ' on 1 in 5.' : 'Too close to the 5 PM break for a 15-minute look.');
    };
    put('stopN', 'Buying and selling at the start time with no idea behind it, ' + D.stops.n + ' sessions, sized to the last ' + D.late_n + '. Tested on later days: a line that 50 in 100 should reach was reached by ' + D.stops.check.p50 + ', one for 80 by ' + D.stops.check.p80 + '. This is noise, not a stop to use: a wider stop also loses more when it is hit.');
    const setSt = (x, w) => { st.x = H.clamp(x, 1, 999); if (w !== false) si.value = String(+st.x.toFixed(2)); stopShow(); };
    const stSt = (d) => setSt(Math.round(st.x) + d * (st.x + d * 0.1 >= 20 ? 5 : 1));
    document.getElementById('stDn').addEventListener('click', () => stSt(-1)); document.getElementById('stUp').addEventListener('click', () => stSt(1));
    si.addEventListener('focus', () => si.select()); si.addEventListener('input', () => { const v = parseFloat(si.value.replace(',', '.')); if (isFinite(v) && v > 0) setSt(v, false); }); si.addEventListener('change', () => setSt(st.x));
    const now0 = nowMinute();
    const show = () => {
      const m = S.sel, x = norm(m), k = x / slow;
      put('big', f1(x) + ' pts'); put('asof', 'usual at ' + clock(m));
      put('usd', '$' + H.int(x * 2)); put('p90', f1(p90[m] * D.late) + ' pts'); put('p90K', '1 in 10 is bigger at ' + clock(m));
      oneLine(k >= 1.5 ? 'One ' + clock(m) + ' minute lately travels about ' + f1(x) + ' points, ' + (k >= 10 ? Math.round(k) : k.toFixed(1)) + 'x the quietest half hour of the day.'
        : 'This is a quiet minute: ' + f1(x) + ' points is all it travels lately. 9:30 AM does ' + f1(norm(OPEN)) + '.');
      cv.setAttribute('aria-valuetext', clock(m) + ', usually ' + f1(x) + ' points'); cv.setAttribute('aria-valuenow', m);
      if (S.paint) S.paint(m);
      if (!S.own) setMy(x); else check();
      stopShow();
    };
    const set = (m, jump) => { m = H.clamp(Math.round(m), 0, N - 1); if (m === S.sel && !jump) return; S.sel = m; if (sc) sc.value(m); show(); if (S.redraw) S.redraw(); };
    S.set = set;
    cv.setAttribute('aria-valuemin', 0); cv.setAttribute('aria-valuemax', N - 1);
    S.sel = now0 == null ? OPEN : now0;
    sc = scrub({ label: 'Time of day, New York', n: N, value: S.sel, walk: true, fmt: clock, on: (i) => { S.sel = i; if (S.jump) S.jump(i); show(); if (S.redraw) S.redraw(); } });
    { const b = document.querySelector('.hub-scrub-b'); if (b) b.remove(); }                              // the ride is the play button here
    { let px0 = 0, s0 = 0, moved = false, id = null;
      cv.addEventListener('pointerdown', (e) => { id = e.pointerId; px0 = e.clientX; s0 = S.sel; moved = false; try { cv.setPointerCapture(id); } catch (x) { /* */ } if (S.stop) S.stop(); });
      cv.addEventListener('pointermove', (e) => { if (e.pointerId !== id) return; const d = e.clientX - px0; if (Math.abs(d) > 4) moved = true; if (moved) set(s0 - d / (cv.clientWidth / (cv.clientWidth > 520 ? 91 : 61))); });
      const up = (e) => { if (e.pointerId !== id) return; id = null; if (!moved && e.type === 'pointerup') { const sp = cv.clientWidth > 520 ? 91 : 61, r = cv.getBoundingClientRect(); set(S.sel - (sp >> 1) + Math.floor((e.clientX - r.left) / r.width * sp)); } };
      cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
      cv.addEventListener('keydown', (e) => { const k = { ArrowLeft: -1, ArrowRight: 1, PageDown: -60, PageUp: 60 }[e.key]; if (k) { e.preventDefault(); set(S.sel + k); } }); }
    const step = (d) => { S.own = true; const x = S.my; setMy(Math.max(1, Math.round(x) + d * (x >= 40 ? 5 : 1))); };
    document.getElementById('mvDn').addEventListener('click', () => step(-1)); document.getElementById('mvUp').addEventListener('click', () => step(1));
    inp.addEventListener('focus', () => inp.select());
    inp.addEventListener('input', () => { const v = parseFloat(inp.value.replace(',', '.')); if (isFinite(v) && v >= 0) { S.own = true; setMy(v, false); } });
    inp.addEventListener('change', () => { const v = parseFloat(inp.value.replace(',', '.')); if (!isFinite(v)) { S.own = false; setMy(norm(S.sel)); } });
    new ResizeObserver(strip).observe(cv); new MutationObserver(strip).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    setSt(40); show(); S.slide = (m) => { S.sel = m; sc.value(m); show(); };
}

const HUB = {
  id: 'heartbeat', still: 6, bloom: { strength: 0.55, radius: 0.7, threshold: 0.35 },
  orbit: { yaw: 0.12, pitch: 0.92, dist: 150, minPitch: 0.12, maxPitch: 1.5, minDist: 40, maxDist: 260, drift: 0.1 },
  data: () => json('../../nq/hubs/nqbeat.json').catch(() => { document.body.classList.add('dh-nodata'); throw new Error('the nightly file has not reached this phone yet'); }),

  text(D) {
    const late = Math.round(100 * (D.late - 1));
    put('where', 'NQ minutes to ' + H.md(D.to));
    put('span', D.n + ' sessions to ' + H.md(D.to) + ', ' + D.to.slice(0, 4));
    put('late', late === 0 ? 'as usual' : (late > 0 ? '+' : '−') + Math.abs(late) + '%');
    put('lateK', D.late_n + ' newest sessions against the year');
    const A = D.after, w = A.way.find((x) => x.k === 15);
    put('aftLine', 'It stays fast: ' + A.speed.map((s) => s.x.toFixed(1) + 'x normal ' + (s.k === 1 ? 'the next minute' : s.k + ' min later')).filter((_, i) => i === 0 || i === 2 || i === 4).join(', ') + '. The way it goes on is a coin toss: 15 minutes later price had kept the direction ' + w.same + '% of the time.');
    put('aftN', 'Fast = the top 10% for its own minute: ' + H.int(A.n) + ' minutes in ' + D.n + ' sessions. The range on ' + w.same + '% is ' + w.ci[0] + ' to ' + w.ci[1] + '%, and all minutes give ' + w.base + '%. Part of the speed is simply a fast day.');
    const ab = document.getElementById('aft');
    for (const s of A.way) { const d = document.createElement('div'); d.innerHTML = '<span></span><span class="dh-tr"><i></i><u style="left:50%"></u></span><span></span>'; d.children[0].textContent = s.k + ' min later'; d.querySelector('i').style.width = s.same + '%'; d.children[2].textContent = s.same + '% same'; ab.appendChild(d); }
    const Y = D.years.rows, lo = Math.min(...Y.slice(0, -1).map((r) => r.alike));
    put('yrLine', 'Yes. Louder in some years, but the same shape: every year since 2021 lines up at least ' + lo.toFixed(2) + ' out of 1 with ' + Y[Y.length - 1].y + '.');
    const mx = Math.max(...Y.flatMap((r) => r.line)), yb = document.getElementById('years');
    for (const r of Y) {
      const d = document.createElement('div'), n = r.line.length;
      d.innerHTML = '<span></span><svg viewBox="0 0 ' + n + ' 32" preserveAspectRatio="none" aria-hidden="true"><path d="M0 32' + r.line.map((v, i) => 'L' + i + ' ' + (32 - 32 * v / mx).toFixed(1)).join('') + 'L' + n + ' 32Z"/></svg><span></span>';
      d.children[0].textContent = r.y; d.children[2].textContent = r.n + ' days'; yb.appendChild(d);
    }
    put('src', 'Source: ' + D.source + ', ' + D.from + ' to ' + D.to + '. ' + D.notes.join(' ') + ' The normal is the year times the last ' + D.late_n + ' sessions. Checked on ' + D.check.n + ' later sessions: the 1-in-10 line was passed by ' + D.check.adj + ' in 100 minutes (without that step ' + D.check.raw + ').');
    const bb = document.getElementById('beats');
    for (const b of [...D.beats].sort((a, c) => a.m - c.m)) {
      const e = document.createElement('button'); e.type = 'button'; e.innerHTML = '<b></b><span></span>'; e.firstChild.textContent = clock(b.m);
      const big = b.x90 > b.x * 1.3; e.lastChild.textContent = big ? b.x90.toFixed(1) + 'x on its big days' : b.x.toFixed(1) + 'x its neighbors';
      e.addEventListener('click', () => { if (S.set) S.set(b.m, true); }); bb.appendChild(e);
    }
    sheet(D);
  },

  build(ctx, D) {
    const { lite, tag } = ctx, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(34, 1, 0.05, 900);
    const med = D.q[2].map((x) => x / 4), p90 = D.q[4].map((x) => x / 4), norm = (m) => med[m] * D.late;
    const time = { value: 0 }, ride = { value: 0 }, selU = { value: OPEN };

    /* pace: the time a cell needs to reach each minute (a fast minute = far in little time) */
    const T = new Float32Array(N + 1); for (let i = 0; i < N; i++) T[i + 1] = T[i] + 1 / (3 + med[i] * 0.9);
    const LEN = T[N];

    /* the two walls */
    const tube = (rad, seg) => {
      const n = N, P = new Float32Array(n * (seg + 1) * 3), Nn = new Float32Array(P.length), A = new Float32Array(n * (seg + 1) * 3), ix = new Uint32Array((n - 1) * seg * 6);
      let k = 0, q = 0;
      for (let i = 0; i < n; i++) {
        const f = phi(i + 0.5), sx = Math.sin(f), sz = Math.cos(f), r = rad[i], dr = (rad[Math.min(n - 1, i + 1)] - rad[Math.max(0, i - 1)]) / 2 / (R * TAU / 1440);
        for (let j = 0; j <= seg; j++, k++) {
          const a = j / seg * TAU, ca = Math.cos(a), sa = Math.sin(a), L = Math.hypot(1, dr);
          P.set([sx * (R + r * ca), r * sa, sz * (R + r * ca)], k * 3);
          const tx = -sz, tz = sx;                                                  // the way time runs (clockwise)
          Nn.set([(sx * ca - tx * dr) / L, sa / L, (sz * ca - tz * dr) / L], k * 3);
          A.set([i, T[i], heatOf(med[i])], k * 3);
          if (i < n - 1 && j < seg) { ix.set([k, k + 1, k + seg + 1, k + 1, k + seg + 2, k + seg + 1], q); q += 6; }
        }
      }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(Nn, 3)); g.setAttribute('aD', new THREE.BufferAttribute(A, 3)); g.setIndex(new THREE.BufferAttribute(ix, 1));
      return g;
    };
    const VERT = 'attribute vec3 aD; varying vec3 vW; varying vec3 vN; varying vec3 vD; void main(){ vD = aD; vN = normal; vW = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }';
    const U = { uT: time, uRide: ride, uSel: selU };
    const core = new THREE.Mesh(tube(med.map((x) => x * PT), lite ? 14 : 22), new THREE.ShaderMaterial({ uniforms: U, vertexShader: VERT, transparent: true, side: THREE.DoubleSide,
      fragmentShader: GLSL + RAMP + `uniform float uT; uniform float uRide; uniform float uSel; varying vec3 vW; varying vec3 vN; varying vec3 vD;
        void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW); if (dot(n, V) < 0.) n = -n; float nv = max(dot(n, V), 0.);
          vec3 h = heat(vD.z); float wave = fract(vD.y * 1.2 - uT * .55); wave = pow(wave, 6.) + .25 * pow(1. - wave, 14.);
          float dim = (vD.x >= ${OPEN}. && vD.x < ${CLOSE}.) ? 1. : .8;
          vec3 c = h * (.10 + .55 * max(dot(n, vec3(-.35,.8,.48)), 0.)) + h * wave * (.5 + vD.z) + studio(reflect(-V, n), h, .35) * (.10 + .5 * pow(1. - nv, 4.));
          float s = 1. - smoothstep(.4, 1.6, abs(vD.x - uSel)); c = mix(c * dim, vec3(1.), s * .8);
          gl_FragColor = vec4(film(c), 1. - uRide); }` }));
    const glass = new THREE.Mesh(tube(p90.map((x) => x * PT), lite ? 24 : 44), new THREE.ShaderMaterial({ uniforms: U, vertexShader: VERT, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, side: THREE.DoubleSide,
      fragmentShader: GLSL + RAMP + `uniform float uT; uniform float uRide; varying vec3 vW; varying vec3 vN; varying vec3 vD;
        void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW); float nv = abs(dot(n, V)); vec3 h = heat(vD.z);
          float rim = pow(1. - nv, 3.5), sp = pow(max(dot(reflect(-V, n), normalize(vec3(-.5,.8,.35))), 0.), 48.);
          float d = length(cameraPosition - vW), wave = pow(fract(vD.y * 1.2 - uT * .55), 6.);
          vec3 c = mix(h, vec3(1.), .25) * rim * .6 + vec3(1.,.9,.92) * sp * .3;
          float five = 1. - smoothstep(.06, .16, abs(fract(vD.x / 5. + .5) - .5) * 5.), hr = 1. - smoothstep(.1, .3, abs(fract(vD.x / 60. + .5) - .5) * 60.);
          float an = abs(atan(vW.y, length(vW.xz) - 40.)), fl = vD.y * 60. - uT * 5.;
          float vein = pow(n2(vec2(an * 5. + 40., fl * .22)), 3.) + .6 * pow(n2(vec2(an * 13. + 90., fl * .5)), 4.);
          vec3 in1 = h * (.035 + .10 * nv + .85 * vein) + mix(h, vec3(1.), .35) * (five * .20 + hr * .75);
          c = mix(c, film(in1 * exp(-d * .075) * 1.5), uRide); gl_FragColor = vec4(c, uRide); }` }));
    core.renderOrder = 1; glass.renderOrder = 3; scene.add(core, glass);

    /* the cells: evenly spaced in TIME, so they crowd where price is slow. A small table turns time into the minute and its two walls */
    const M = 2048, tab = new Float32Array(M * 4); let w = 0;
    for (let i = 0; i < M; i++) {
      const t = LEN * (i + 0.5) / M; while (w < N - 1 && T[w + 1] < t) w++;
      tab.set([w + (t - T[w]) / (T[w + 1] - T[w]), med[w] * PT, p90[w] * PT, heatOf(med[w])], i * 4);
    }
    const tt = new THREE.DataTexture(tab, M, 1, THREE.RGBAFormat, THREE.FloatType); tt.needsUpdate = true;
    const NC = lite ? 1200 : 2600, cg = new THREE.InstancedBufferGeometry(), ball = new THREE.SphereGeometry(1, lite ? 9 : 16, lite ? 6 : 9); cg.index = ball.index; cg.setAttribute('position', ball.attributes.position);
    const rnd = H.rng(1226), seed = new Float32Array(NC * 4); for (let i = 0; i < NC * 4; i++) seed[i] = rnd();
    cg.setAttribute('aR', new THREE.InstancedBufferAttribute(seed, 4)); cg.instanceCount = NC;
    const cells = new THREE.Mesh(cg, new THREE.ShaderMaterial({ uniforms: { uT: time, uTab: { value: tt }, uRide: ride }, 
      vertexShader: `attribute vec4 aR; uniform float uT; uniform float uRide; uniform sampler2D uTab; varying vec3 vN; varying vec3 vW; varying float vH;
        void main(){ vec4 k = texture2D(uTab, vec2(fract(aR.x + uT * .55 / ${(1.2 * LEN).toFixed(4)}), .5));
          float gap = max(k.z - k.y, .02), sz = min(.30, gap * .42) * (.7 + .5 * aR.w), r = mix(k.y + sz, max(k.y + sz, k.z - sz), sqrt(aR.y)), a = aR.z * 6.2832 + uT * .15 * (aR.w - .5);
          float f = 6.283185 * (1125. - k.x) / 1440.; vec3 o = vec3(sin(f), 0., cos(f)), c = o * (${R}. + r * cos(a)) + vec3(0., r * sin(a), 0.);
          float q = aR.w * 6.28 + uT * (1. + aR.y), s1 = sin(q), c1 = cos(q), s2 = sin(aR.z * 9.), c2 = cos(aR.z * 9.);
          vec3 p = position * vec3(1., .36 + .3 * dot(position.xz, position.xz), 1.), n = normalize(position * vec3(.5, 1.6, .5));
          mat3 m = mat3(c1, s1 * c2, s1 * s2, -s1, c1 * c2, c1 * s2, 0., -s2, c2); p = m * p * sz; vN = m * n; vW = c + p; vH = k.w; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); }`,
      fragmentShader: GLSL + RAMP + `varying vec3 vN; varying vec3 vW; varying float vH; uniform float uRide; void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW), h = heat(vH); float nv = max(dot(n, V), 0.), d = length(cameraPosition - vW);
          vec3 c = h * (.14 + .75 * max(dot(n, vec3(-.35,.8,.48)), 0.)) + mix(h, vec3(1.), .55) * (pow(1. - nv, 3.) * .5 + pow(max(dot(reflect(-V, n), vec3(-.35,.8,.48)), 0.), 20.) * .6);
          gl_FragColor = vec4(film(c * mix(1., exp(-d * .05), uRide)), 1.); }` }));
    cells.frustumCulled = false; cells.renderOrder = 2; scene.add(cells);

    /* the years: thin rings inside, the bump outwards = the usual 5 minutes in % of price */
    const Y = D.years.rows, ymax = Math.max(...Y.flatMap((r) => r.line)), yl = [];
    Y.forEach((r, j) => {
      const base = 11 + j * 3.1, p = []; r.line.forEach((v, i) => { const f = phi(i * 5 + 2.5), q = base + 3.4 * v / ymax; p.push(Math.sin(f) * q, 0, Math.cos(f) * q); });
      const c = new THREE.Color().setRGB(0.20 + 0.10 * j, 0.09 + 0.03 * j, 0.14 + 0.04 * j), L = lines(segs(p), c, j === Y.length - 1 ? 2 : 1.4, { a: 1, solid: true }); scene.add(L.mesh); yl.push(L);
    });
    /* the dial: an hour tick outside, long at the opens */
    const tk = []; for (let h = 0; h <= 23; h++) { const f = phi(h * 60), a = R + 13, b = a + (h % 6 === 0 ? 2.4 : 1.1); tk.push(Math.sin(f) * a, 0, Math.cos(f) * a, Math.sin(f) * b, 0, Math.cos(f) * b); }
    const dial = lines(new Float32Array(tk), new THREE.Color(0x8b8f9e), 1.2, { a: 0.6 }); scene.add(dial.mesh);
    const arc = []; for (let s = OPEN; s <= CLOSE; s += 5) { const f = phi(s); arc.push(Math.sin(f) * (R + 13), 0, Math.cos(f) * (R + 13)); }
    const day = lines(segs(arc), new THREE.Color(0xc24a60), 2, { a: 1, solid: true }); scene.add(day.mesh);

    /* the picked minute: a hoop round the glass; the minute it is now: a white bead */
    const hoop = new THREE.Mesh(new THREE.TorusGeometry(1, 0.02, 8, 64), new THREE.MeshBasicMaterial({ color: 0xffffff })); scene.add(hoop);
    const bead = new THREE.Mesh(new THREE.SphereGeometry(0.7, 16, 12), new THREE.MeshBasicMaterial({ color: 0xffffff })); scene.add(bead);
    const at = (m, out, up) => { const f = phi(m + 0.5); return new THREE.Vector3(Math.sin(f) * (R + out), up || 0, Math.cos(f) * (R + out)); };

    const tags = [], mk = (html, m, out, key) => { const g = { el: tag(html, '#FF8FA3'), p: at(m, out), key }; tags.push(g); return g; };
    mk('6 PM', 0, 15); mk('Midnight', 360, 15); mk('London 3 AM', 540, 15); mk('8:30 AM', 870, 15); mk('Noon', 1080, 15); mk('4 PM', 1320, 15);
    Y.forEach((r, j) => { if (j === 0 || j === Y.length - 1) { const g = mk(String(r.y), 60, -(R - 11 - j * 3.1)); g.p.y = 0; } });
    const sTag = { el: tag('<b></b> <i></i>', '#FFFFFF'), p: new THREE.Vector3(), key: true }; tags.push(sTag);

    /* the ride: the camera inside the glass, moving with the cells */
    let riding = false, rs = 0; S.jump = (i) => { if (riding) rs = i; };
    const rb = document.createElement('button'); rb.type = 'button'; rb.className = 'dh-ride'; rb.textContent = 'Ride the day'; rb.hidden = still() || ctx.still;
    document.querySelector('.hub-sheet').appendChild(rb);
    const stop = () => { if (!riding) return; riding = false; rb.textContent = 'Ride the day'; document.body.classList.remove('is-riding'); };
    S.stop = stop;
    rb.addEventListener('click', () => { if (riding) { stop(); return; } riding = true; rs = S.sel >= 1300 ? 0 : Math.max(0, S.sel - 6); rb.textContent = 'Stop'; document.body.classList.add('is-riding'); });
    const P = new THREE.Vector3(), A = new THREE.Vector3(), Q0 = new THREE.Quaternion(), P0 = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), mtx = new THREE.Matrix4(), sm = { r: 1 };
    const wall = (s) => { let a = 0, n = 0; for (let i = -3; i <= 3; i++) { const j = Math.round(s) + i; if (j >= 0 && j < N) { a += p90[j]; n++; } } return a / n * PT; };

    S.redraw = ctx.redraw;
    S.paint = (m) => {
      selU.value = m; sTag.el.querySelector('b').textContent = clock(m); sTag.el.querySelector('i').textContent = f1(norm(m)) + ' pts'; sTag.w = null;
      const r = p90[m] * PT + 0.5, f = phi(m + 0.5); hoop.scale.setScalar(r); hoop.position.set(Math.sin(f) * R, 0, Math.cos(f) * R); hoop.rotation.y = f + Math.PI / 2; sTag.p.copy(at(m, 0, r + 1.5));
    };
    S.paint(S.sel);
    const tens = []; for (let m = 5; m < N; m += 10) if (!D.beats.some((b) => Math.abs(b.m - m) < 6)) tens.push({ m });       // a tap anywhere on the artery finds a minute
    let nt = 0;
    const B = {
      scene, camera: cam, target: new THREE.Vector3(0, 0, 0), tags,
      picks: () => [...D.beats, ...tens].map((b) => ({ p: at(b.m, 0, med[b.m] * PT), title: clock(b.m), kick: b.x ? 'A minute that beats' : 'Usual minute', color: '#FF6B84', m: b.m,
        rows: [['Usual size', f1(norm(b.m)) + ' points'], ['1 in 10 passes', f1(p90[b.m] * D.late) + ' points'], b.x ? ['Next to its neighbors', b.x.toFixed(1) + 'x'] : ['One micro', '2 dollars a point']], note: b.x && b.x90 > b.x * 1.3 ? 'Quiet on most days, violent on its big days: on those it runs ' + b.x90.toFixed(1) + 'x the minutes around it.' : '' })),
      onPick(it) { if (it) S.set(it.m); },
      update(t, dt) {
        time.value = t;
        if (t - nt > 5 || !nt) { nt = t || 0.01; const n = nowMinute(); bead.visible = n != null; if (n != null) bead.position.copy(at(n, 13)); }
        if (riding) { rs += dt * (3 + med[H.clamp(Math.round(rs), 0, N - 1)] * 0.12) * 1.8; if (rs >= N - 12) { rs = N - 12; stop(); } const m = Math.round(rs); if (m !== S.sel) S.slide(m); }
        const to = riding ? 1 : 0; ride.value += (to - ride.value) * Math.min(1, dt * 2.6); if (Math.abs(to - ride.value) < 0.002) ride.value = to;
        const k = ride.value; core.visible = k < 0.98; glass.material.depthWrite = k > 0.9; hoop.visible = k < 0.4; for (const l of yl) l.mesh.visible = k < 0.6; dial.mesh.visible = day.mesh.visible = k < 0.6;
        for (const g of tags) g.hide = k > 0.3;
        if (k > 0) {
          sm.r += (wall(rs) - sm.r) * Math.min(1, dt * 5);
          const f = phi(rs), f2 = phi(rs + 24 + sm.r * 9), y = sm.r * 0.12;                 // the middle of the artery, looking down the bend
          P.set(Math.sin(f) * R, y, Math.cos(f) * R); A.set(Math.sin(f2) * R, y * 0.4, Math.cos(f2) * R);
          mtx.lookAt(P, A, up); Q0.setFromRotationMatrix(mtx); P0.copy(cam.position);
          const e = k * k * (3 - 2 * k); cam.position.lerpVectors(P0, P, e); cam.quaternion.slerp(Q0, e); const fv = 34 + 34 * e; if (cam.fov !== fv) { cam.fov = fv; cam.updateProjectionMatrix(); }
        } else if (cam.fov !== 34) { cam.fov = 34; cam.updateProjectionMatrix(); }
      },
      dispose() { tt.dispose(); },
    };
    return filmed(B, { hw: innerWidth < 900 ? 51 : 57, hh: 50, dist: 150, redraw: ctx.redraw });
  },
};

if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
export default HUB;
