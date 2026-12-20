/* Hub 10 · Rates & Fed (day-1219-newhubs, owner 12-19: "Lock in with all of the data ports ... get more data hubs").
 * The US Treasury daily par yield curve for the last ~260 sessions as a 3D surface (nq/hubs/rates.json, built nightly by
 * tools/hubs/rates_build.py): maturity across (1 month -> 30 years), days from the back (a year ago) to the front (today), height and
 * heat = the yield, a contour every quarter point. Today's curve is a lit tube along the front with its key yields. On the right a wall
 * holds the 2s10s spread over the same days (above the zero line blue, an inverted curve glows red). Fed decision days cross the surface
 * as scan lines with NQ futures' 2 PM -> 4 PM move. Above it all float the latest FOMC statement's changed sentences against the one
 * before as redline cards (added green, removed red strike). Market data only, never an account; no $ figure.
 * day-1220-hubs-rates: a smoother surface (light 5-day smoothing behind the front + a monotone cubic across maturities), a glowing 'today'
 * tube with a light running along it, TIPS real yields as a teal curtain under today's curve (its height = the inflation priced in),
 * the 2s10s in plain words (inverted / steepening / flattening), a live countdown to the next Fed statement (2 PM ET) with NQ's usual
 * 2-4 PM move on Fed days, and 'the curve says ...' as the Today line. */
import { boot, json, put, H, THREE } from './hubs.js?v=7';

const W = 12, D = 18, HS = 4.2, DOC = document;
const MLAB = ['1M', '3M', '6M', '1Y', '2Y', '3Y', '5Y', '7Y', '10Y', '20Y', '30Y'];

function etToday() {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date()).slice(0, 10);
}
const dayN = (iso) => Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10)) / 864e5;
const sbp = (x) => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(Math.round(x)) + ' bp';
const sgn = (x, d = 0) => (x > 0 ? '+' : x < 0 ? '−' : '') + H.pts(Math.abs(x), d);
/* the changed sentences, the biggest change first (the rate sentence before a vote count) */
const changedOf = (red) => ((red && red.s) || []).filter((x) => x.k !== 'same')
  .map((x) => [x, x.w.filter((w) => w[0] !== '=').reduce((a, w) => a + w[1].split(' ').length, 0)]).sort((a, b) => b[1] - a[1]).map((x) => x[0]);
const esc = (s) => String(s).replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));

/* one redline card: a sentence with its word changes, drawn on a canvas (green added, red struck) */
function card(ws, kind, head0) {
  const cw = 1024, pad = 44, fs = 34, lh = 48, c = DOC.createElement('canvas'), g = c.getContext('2d');
  const font = (b) => (b ? '600 ' : '400 ') + fs + 'px Inter, system-ui, -apple-system, "Segoe UI", sans-serif';
  const toks = [];
  for (const [op, txt] of ws) for (const w of txt.split(/\s+/)) if (w) toks.push([op, w]);
  /* keep long unchanged runs short: 6 words of context each side of a change */
  const near = toks.map((t, i) => t[0] !== '=' || toks.slice(Math.max(0, i - 6), i + 7).some((x) => x[0] !== '='));
  const show = []; let gap = false;
  toks.forEach((t, i) => { if (near[i]) { if (gap && show.length) show.push(['…gap', '·']); show.push(t); gap = false; } else gap = true; });
  if (gap) show.push(['…gap', '·']);
  g.font = font(false);
  const lines = [[]]; let x = 0;
  for (const t of show) {
    g.font = font(t[0] !== '='); const w = g.measureText(t[1] + ' ').width;
    if (x + w > cw - pad * 2 && lines[lines.length - 1].length) { lines.push([]); x = 0; }
    lines[lines.length - 1].push([t[0], t[1], x, w]); x += w;
  }
  const L = lines.slice(0, 6), head = 54;
  c.width = cw; c.height = head + L.length * lh + pad;
  g.fillStyle = 'rgba(4,10,24,0.86)'; g.strokeStyle = 'rgba(120,170,255,0.55)'; g.lineWidth = 3;
  const r = 22; g.beginPath(); g.moveTo(r, 2); g.arcTo(cw - 2, 2, cw - 2, c.height - 2, r); g.arcTo(cw - 2, c.height - 2, 2, c.height - 2, r); g.arcTo(2, c.height - 2, 2, 2, r); g.arcTo(2, 2, cw - 2, 2, r); g.closePath(); g.fill(); g.stroke();
  g.font = '600 22px ui-monospace, "SF Mono", Menlo, monospace'; g.fillStyle = kind === 'add' ? '#5CF2A0' : kind === 'del' ? '#FF6B76' : '#9CC2FF';
  g.fillText((head0 ? head0 + ' · ' : '') + (kind === 'add' ? 'NEW SENTENCE' : kind === 'del' ? 'SENTENCE DROPPED' : 'WORDING CHANGED'), pad, 38);
  L.forEach((ln, i) => {
    const y = head + 16 + i * lh + fs * 0.8;
    for (const [op, w, xx, ww] of ln) {
      g.font = font(op === '+' || op === '-');
      g.fillStyle = op === '+' ? '#5CF2A0' : op === '-' ? '#FF6B76' : op === '…gap' ? 'rgba(200,215,240,0.4)' : 'rgba(225,235,250,0.82)';
      g.fillText(w, pad + xx, y);
      if (op === '-') { g.fillRect(pad + xx, y - fs * 0.32, ww - g.measureText(' ').width, 3); }
      if (op === '+') { g.fillRect(pad + xx, y + 7, ww - g.measureText(' ').width, 3); }
    }
  });
  const t = new THREE.CanvasTexture(c); t.needsUpdate = true; t.minFilter = THREE.LinearFilter; t.generateMipmaps = false;
  return { t, a: c.width / c.height };
}

/* the live countdown to the next Fed statement (2:00 PM ET on the decision day, rates.json fomc.next_at): one text node, once a second,
   only while the page shows (no layout read, nothing drawn) */
let cdT = 0;
function countdown(f) {
  const at = Date.parse((f && f.next_at) || ''); if (!isFinite(at)) return;
  const el = DOC.querySelector('[data-k="fedK"]'); if (!el) return;
  const tick = () => {
    if (DOC.hidden) return;
    const s = Math.round((at - Date.now()) / 1000);
    if (s <= -7200) { el.textContent = 'Fed decided today · 2 PM ET'; return; }
    if (s <= 0) { el.textContent = 'Fed statement out · NQ\'s big window now'; return; }
    const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60), x = s % 60, p2 = (v) => String(v).padStart(2, '0');
    el.textContent = 'Next Fed decision · in ' + (d ? d + 'd ' : '') + p2(h) + ':' + p2(m) + ':' + p2(x);
    if (window.HUB) window.HUB.countdown = el.textContent;
  };
  clearInterval(cdT); tick(); cdT = setInterval(tick, 1000);
  DOC.addEventListener('visibilitychange', tick);
}

const hub = {
  id: 'rates', still: 9, clear: 0x01030a,
  bloom: { strength: 0.85, radius: 0.5, threshold: 0.42 },
  orbit: { yaw: -0.55, pitch: 0.42, dist: 27, minPitch: 0.06, maxPitch: 1.3, drift: 0.12 },
  scout: { match: /^UST YIELDS/, prefer: /10-year Treasury/i },
  one({ r, today }) {                                       // day-1219-hubfix: today in one line, from the curve on the page
    const st = typeof r.story === 'string' ? (/^.*?\.(?=\s|$)/.exec(r.story) || [''])[0] : '';
    if (st.length > 30) return st;                            // day-1220-hubs-rates: 'the curve says ...' (rates_build.curve_story)
    const s = r.summary || {}, f = r.fomc || {}, dd = f.next ? dayN(f.next) - dayN(today) : null;
    return H.md(s.d) + ': 10-year ' + H.pts(s.y10, 2) + '%, ' + sbp(s.bp10_wk) + ' on the week; the curve is '
      + (s.inverted ? 'inverted (2s10s ' + sbp(s.s210) + ')' : 'upward (2s10s ' + sbp(s.s210) + ')')
      + (f.next ? '; next Fed decision ' + H.md(f.next) + (dd <= 0 ? ', today.' : ', in ' + dd + ' d.') : '.');
  },
  async data() {
    const r = await json('../../nq/hubs/rates.json');
    const rows = (r.curve || []).filter((x) => x && x.length === 12 && x.slice(1).every((v) => isFinite(v)));
    if (rows.length < 30) throw new Error('nq/hubs/rates.json has too few curve days');
    return { r, rows, today: etToday() };
  },
  text({ r, today }) {
    const s = r.summary || {}, f = r.fomc || {}, nq = r.nq || {};
    put('span', H.md(s.d));
    put('big', H.pts(s.y10, 2) + '%'); put('bigK', '10-year · ' + sbp(s.bp10_wk) + ' this week');
    const note = r.note || {}, rs = (r.real || {}).summary || null;
    put('s210', sbp(s.s210)); put('s210K', '2s10s · ' + (note.state || (s.inverted ? 'inverted' : 'upward')));
    const dd = f.next ? dayN(f.next) - dayN(today) : null;
    put('fed', f.next ? H.md(f.next) + ' · 2 PM' : '—'); put('fedK', f.next ? 'Next Fed decision · ' + (dd <= 0 ? 'today' : 'in ' + dd + ' d') : 'Next Fed decision');
    countdown(f);
    put('nqf', nq.abs_mv ? '±' + H.int(nq.abs_mv) + ' pts' : '—');
    put('nqfK', nq.base && nq.base.abs_mv ? 'NQ 2-4 PM, Fed days · ±' + H.int(nq.base.abs_mv) + ' normal' : 'NQ 2-4 PM, Fed days');
    put('r10', rs ? H.pts(rs.r10, 2) + '%' : '—'); put('r10K', '10-yr after inflation');
    put('be10', rs ? H.pts(rs.be10, 2) + '%' : '—'); put('be10K', 'Inflation priced in');
    put('s3m', sbp(s.s3m10)); put('s3mK', '3-mo to 10-yr gap' + (s.s3m10 < 0 ? ' · inverted' : ''));
    for (const k of ['cap', 'red']) {                              // a phone folds these to one line: a tap opens them
      const e = DOC.querySelector('[data-k="' + k + '"]'); if (e && !e.dataset.fold) { e.dataset.fold = '1'; e.addEventListener('click', () => e.classList.toggle('is-open')); }
    }
    const slope = s.inverted ? 'inverted: the 2-year pays more than the 10-year (' + sbp(s.s210) + ')' : 'upward: the 10-year pays ' + sbp(s.s210).replace('+', '') + ' over the 2-year';
    put('cap', 'Back = a year ago, front = today (the bright tube); left 1 month to right 30 years; higher and hotter = higher yield; blue lines = Fed days; teal = yields after inflation. The curve is ' + slope + '.');
    const el = DOC.querySelector('[data-k="red"]');
    if (el && f.red && f.latest) {
      const n = f.red.n || {}, ch = (n.chg || 0) + (n.add || 0) + (n.del || 0);
      const first = changedOf(f.red)[0];
      let ex = '';
      if (first) {
        const ws = first.w, i = ws.findIndex((w) => w[0] !== '=');
        const parts = ws.slice(Math.max(0, i - 1), i + 3).map(([op, t]) => {
          const tt = op === '=' ? t.split(' ').slice(-5).join(' ') : t;
          return op === '+' ? '<ins>' + esc(tt) + '</ins>' : op === '-' ? '<del>' + esc(tt) + '</del>' : esc(tt);
        });
        ex = ' “' + parts.join(' ') + '”';
      }
      el.innerHTML = '<b>Fed ' + H.md(f.latest) + (f.action ? ' · ' + esc(f.action) + (f.range ? ' to ' + esc(f.range) : '') : '') + '</b> · ' + ch + ' of ' + (ch + (n.same || 0)) +
        ' sentences changed vs ' + H.md(f.prev) + ':' + ex;
    }
  },
  build(ctx, { r, rows }) {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 400);
    const glow = ctx.glowTexture();
    const n = rows.length, nm = 11;
    let ymin = Infinity, ymax = -Infinity;
    rows.forEach((rw) => rw.slice(1).forEach((v) => { ymin = Math.min(ymin, v); ymax = Math.max(ymax, v); }));
    /* TIPS: today's real yields (5 / 7 / 10 / 20 / 30 years) sit at their maturities on the same yield scale */
    const RJ = [6, 7, 8, 9, 10], rrow = ((r.real || {}).rows || []).slice(-1)[0];
    const realT = rrow && rrow.length === 6 && rrow.slice(1).every((v) => isFinite(v)) ? rrow.slice(1) : null;
    if (realT) realT.forEach((v) => { ymin = Math.min(ymin, v); });
    ymin = Math.floor(ymin * 2) / 2; ymax = Math.ceil(ymax * 2) / 2;
    const yOf = (v) => (v - ymin) / Math.max(0.25, ymax - ymin) * HS;
    const xOf = (j) => -W / 2 + j / (nm - 1) * W, zOf = (i) => -D / 2 + (n === 1 ? 1 : i / (n - 1)) * D;
    const i2 = 5, i10 = 9;

    /* sky: night blue */
    scene.add(new THREE.Mesh(new THREE.SphereGeometry(180, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'varying vec3 vD; void main(){ float y = vD.y; vec3 c = mix(vec3(0.015,0.03,0.07), vec3(0.002,0.003,0.01), smoothstep(-0.05,0.55,y)); gl_FragColor = vec4(c,1.0); }',
    })));

    /* the surface: one vertex per (day, maturity) blend; yield and inversion per vertex, contours + heat in the shader */
    const sx = ctx.lite ? 60 : 120, sz = ctx.lite ? 150 : 260;
    const geo = new THREE.PlaneGeometry(W, D, sx, sz); geo.rotateX(-Math.PI / 2);
    const pos = geo.attributes.position, nv = pos.count, aY = new Float32Array(nv), aInv = new Float32Array(nv), aDay = new Float32Array(nv);
    /* day-1220-hubs-rates, smoother: the day-to-day jitter is smoothed (a 5-day binomial, fading out over the last 4 days so the front
       edge is today's real curve, the one the tube draws); across maturities a monotone cubic (no overshoot past a real yield) */
    const sm = rows.map((rw, i) => rw.slice(1).map((v, j) => {
      let a = 0, w = 0;
      for (let k = -2; k <= 2; k++) { const q = rows[H.clamp(i + k, 0, n - 1)][1 + j], c = [1, 4, 6, 4, 1][k + 2]; a += q * c; w += c; }
      return H.lerp(a / w, v, H.smooth(n - 5, n - 1, i));
    }));
    const slopes = sm.map((ys) => {                            // Fritsch-Carlson slopes per day, unit spacing
      const d = ys.slice(1).map((v, j) => v - ys[j]), m = new Array(nm);
      m[0] = d[0]; m[nm - 1] = d[nm - 2];
      for (let j = 1; j < nm - 1; j++) m[j] = d[j - 1] * d[j] <= 0 ? 0 : (2 * d[j - 1] * d[j]) / (d[j - 1] + d[j]);
      return m;
    });
    const cub = (i, fj) => {
      const j = Math.min(nm - 2, Math.floor(fj)), t = fj - j, ys = sm[i], m = slopes[i], t2 = t * t, t3 = t2 * t;
      return (2 * t3 - 3 * t2 + 1) * ys[j] + (t3 - 2 * t2 + t) * m[j] + (-2 * t3 + 3 * t2) * ys[j + 1] + (t3 - t2) * m[j + 1];
    };
    const yAt = (x, z) => {
      const fj = H.clamp((x + W / 2) / W, 0, 1) * (nm - 1);
      const fi = H.clamp((z + D / 2) / D, 0, 1) * (n - 1), i = Math.min(n - 2, Math.floor(fi)), ki = fi - i;
      return { v: H.lerp(cub(i, fj), cub(i + 1, fj), ki), inv: H.lerp(rows[i][1 + i10] - rows[i][1 + i2], rows[i + 1][1 + i10] - rows[i + 1][1 + i2], ki) };
    };
    for (let k = 0; k < nv; k++) { const q = yAt(pos.getX(k), pos.getZ(k)); aY[k] = q.v; aInv[k] = q.inv < 0 ? Math.min(1, -q.inv * 4) : 0; pos.setY(k, yOf(q.v)); aDay[k] = (pos.getZ(k) + D / 2) / D; }
    geo.computeVertexNormals();
    geo.setAttribute('aY', new THREE.BufferAttribute(aY, 1)); geo.setAttribute('aInv', new THREE.BufferAttribute(aInv, 1)); geo.setAttribute('aDay', new THREE.BufferAttribute(aDay, 1));
    const U = { uT: { value: 0 }, uA: { value: 0 }, uRev: { value: 0 }, uLo: { value: ymin }, uHi: { value: ymax } };
    const surf = new THREE.Mesh(geo, new THREE.ShaderMaterial({
      uniforms: U, side: THREE.DoubleSide,
      vertexShader: `uniform float uRev; attribute float aY; attribute float aInv; attribute float aDay; varying float vY; varying float vInv; varying float vDay; varying vec3 vN; varying vec3 vW; varying float vX;
        void main(){ vec3 p = position; float rev = smoothstep(aDay - 0.1, aDay, uRev); p.y *= rev; vY = aY; vInv = aInv; vDay = aDay; vN = normalMatrix * normal; vX = position.x;
          vec4 wp = modelMatrix * vec4(p, 1.0); vW = wp.xyz; gl_Position = projectionMatrix * viewMatrix * wp; }`,
      fragmentShader: `uniform float uA; uniform float uT; uniform float uLo; uniform float uHi; varying float vY; varying float vInv; varying float vDay; varying vec3 vN; varying vec3 vW; varying float vX;
        vec3 heat(float k){ vec3 a = vec3(0.02,0.07,0.22), b = vec3(0.08,0.38,0.95), c = vec3(0.35,0.85,1.0), d = vec3(1.0,0.97,0.9);
          return k < 0.4 ? mix(a, b, k / 0.4) : k < 0.8 ? mix(b, c, (k - 0.4) / 0.4) : mix(c, d, (k - 0.8) / 0.2); }
        void main(){
          vec3 n = normalize(vN); vec3 V = normalize(cameraPosition - vW); if (dot(n, V) < 0.0) n = -n;
          float k = clamp((vY - uLo) / max(0.25, uHi - uLo), 0.0, 1.0);
          float dif = 0.45 + 0.55 * max(dot(n, normalize(vec3(-0.3, 0.9, 0.4))), 0.0);
          vec3 col = heat(k) * dif * 0.75;
          float q = vY * 4.0; float cl = smoothstep(0.06, 0.0, abs(fract(q + 0.5) - 0.5)) * 0.55;
          col += vec3(0.6, 0.85, 1.0) * cl * 0.45;
          float mj = (vX + 6.0) / 12.0 * 10.0; float ml = smoothstep(0.05, 0.0, abs(fract(mj + 0.5) - 0.5)) * 0.25;
          col += vec3(0.5, 0.7, 1.0) * ml * 0.35;
          col = mix(col, vec3(1.0, 0.18, 0.22) * (0.6 + 0.4 * sin(uT * 2.0)), vInv * 0.7);
          float fr = pow(1.0 - max(dot(n, V), 0.0), 3.0); col += vec3(0.3, 0.6, 1.0) * fr * 0.25;
          float front = smoothstep(0.985, 1.0, vDay); col += vec3(0.9, 0.97, 1.0) * front * 0.6;
          gl_FragColor = vec4(col * uA * (0.3 + 0.7 * smoothstep(0.0, 0.15, vDay)), 1.0);
        }`,
    }));
    scene.add(surf);

    /* the floor grid under it */
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(W + 3, D + 3), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec2 vU; void main(){ vU = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `uniform float uA; varying vec2 vU; void main(){ vec2 g = abs(fract(vU / 1.5) - 0.5); float l = smoothstep(0.46, 0.5, max(g.x, g.y));
        float e = smoothstep(0.0, 1.5, min(min(vU.x + 7.5, 7.5 - vU.x), min(vU.y + 10.5, 10.5 - vU.y)));
        gl_FragColor = vec4(vec3(0.3, 0.5, 1.0) * (0.02 + l * 0.08) * e * uA, 1.0); }`,
    }));
    floor.rotation.x = -Math.PI / 2; floor.position.y = -0.02; scene.add(floor);

    /* today's curve: a lit tube along the front edge, a bead per maturity */
    const L = rows[n - 1], fz = D / 2 + 0.02;
    const cp = L.slice(1).map((v, j) => new THREE.Vector3(xOf(j), yOf(v) + 0.05, fz));
    /* the 'today' tube: the same monotone cubic as the surface's front edge, a white-hot core inside a blue halo, a light running along it */
    const tp = []; for (let k = 0; k <= 160; k++) { const fj = k / 160 * (nm - 1); tp.push(new THREE.Vector3(-W / 2 + fj / (nm - 1) * W, yOf(cub(n - 1, fj)) + 0.05, fz)); }
    const tcurve = new THREE.CatmullRomCurve3(tp), TU = { uT: U.uT, uA: { value: 0 } };
    const tubeMat = (core) => new THREE.ShaderMaterial({
      uniforms: TU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec2 vUv; varying vec3 vN; varying vec3 vW; void main(){ vUv = uv; vN = normalize(normalMatrix * normal); vec4 wp = modelMatrix * vec4(position,1.0); vW = wp.xyz; gl_Position = projectionMatrix * viewMatrix * wp; }',
      fragmentShader: `uniform float uT; uniform float uA; varying vec2 vUv; varying vec3 vN; varying vec3 vW;
        void main(){ float run = fract(uT * 0.16); float d = abs(vUv.x - run); float pulse = exp(-d * d * 900.0);
          float rim = ${core ? '1.0' : 'pow(1.0 - abs(dot(normalize(vN), normalize(cameraPosition - vW))), 1.6)'};
          vec3 c = ${core ? 'mix(vec3(0.82,0.9,1.0), vec3(1.0), pulse)' : 'mix(vec3(0.18,0.42,1.0), vec3(0.75,0.88,1.0), pulse)'};
          gl_FragColor = vec4(c * rim * uA * (${core ? '0.95 + 0.9 * pulse' : '0.35 + 1.1 * pulse'}), 1.0); }`,
    });
    const tube = new THREE.Mesh(new THREE.TubeGeometry(tcurve, 240, 0.045, 10, false), tubeMat(true));
    const halo = new THREE.Mesh(new THREE.TubeGeometry(tcurve, 240, 0.17, 14, false), tubeMat(false));
    tube.renderOrder = 3; halo.renderOrder = 2; scene.add(halo); scene.add(tube);
    /* hairlines from each key yield down to the floor, so the tube reads as a curve standing at the front */
    const drop = []; cp.forEach((v) => drop.push(v.x, 0, v.z, v.x, v.y, v.z));
    const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.Float32BufferAttribute(drop, 3));
    const dropM = new THREE.LineBasicMaterial({ color: 0x6f9be8, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    scene.add(new THREE.LineSegments(dg, dropM));

    /* TIPS: today's real yields as a teal line under today's curve, the gap between them a curtain (the inflation the market prices in) */
    let realM = null, curM = null;
    if (realT) {
      const rp = realT.map((v, k) => new THREE.Vector3(xOf(RJ[k]), yOf(v) + 0.03, fz + 0.02));
      const rc = new THREE.CatmullRomCurve3(rp).getPoints(60);
      realM = new THREE.LineBasicMaterial({ color: 0x3fe0c5, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
      scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(rc), realM));
      const cv = [], cc = [];
      for (let k = 0; k < 40; k++) {
        const a = k / 40, b = (k + 1) / 40, fa = 6 + a * 4, fb = 6 + b * 4;
        const xa = -W / 2 + fa / (nm - 1) * W, xb = -W / 2 + fb / (nm - 1) * W;
        const ra = new THREE.CatmullRomCurve3(rp).getPoint(a).y, rb = new THREE.CatmullRomCurve3(rp).getPoint(b).y;
        const na = yOf(cub(n - 1, fa)) + 0.05, nb = yOf(cub(n - 1, fb)) + 0.05;
        cv.push(xa, ra, fz + 0.01, xa, na, fz + 0.01, xb, nb, fz + 0.01, xa, ra, fz + 0.01, xb, nb, fz + 0.01, xb, rb, fz + 0.01);
        const lo = [0.02, 0.35, 0.3], hi = [0.05, 0.12, 0.3];
        cc.push(...lo, ...hi, ...hi, ...lo, ...hi, ...lo);
      }
      const cg = new THREE.BufferGeometry(); cg.setAttribute('position', new THREE.Float32BufferAttribute(cv, 3)); cg.setAttribute('color', new THREE.Float32BufferAttribute(cc, 3));
      curM = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
      scene.add(new THREE.Mesh(cg, curM));
    }
    const bp = new THREE.BufferGeometry(); bp.setAttribute('position', new THREE.Float32BufferAttribute(cp.flatMap((v) => [v.x, v.y, v.z]), 3));
    const beads = new THREE.Points(bp, new THREE.PointsMaterial({ size: 0.55, map: glow, color: 0x9cc2ff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    scene.add(beads);
    /* a year ago, the same curve as a ghost at the back */
    const gp = rows[0].slice(1).map((v, j) => new THREE.Vector3(xOf(j), yOf(v) + 0.04, -D / 2 - 0.02));
    const ghost = new THREE.Line(new THREE.BufferGeometry().setFromPoints(new THREE.CatmullRomCurve3(gp).getPoints(80)),
      new THREE.LineBasicMaterial({ color: 0x7f9fd8, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    scene.add(ghost);

    /* the 2s10s wall on the right: zero line, the spread over the days, inverted stretches glow red */
    const xw = W / 2 + 1.1, sp = rows.map((rw) => (rw[1 + i10] - rw[1 + i2]) * 100), spM = Math.max(40, ...sp.map(Math.abs));
    const yz = HS * 0.5, ySp = (b) => yz + b / spM * HS * 0.42;
    const wallP = [], wallC = [];
    for (let i = 0; i < n - 1; i++) {
      const z0 = zOf(i), z1 = zOf(i + 1), a = ySp(sp[i]), b = ySp(sp[i + 1]);
      const c0 = sp[i] < 0 ? [1, 0.2, 0.25] : [0.25, 0.55, 1], c1 = sp[i + 1] < 0 ? [1, 0.2, 0.25] : [0.25, 0.55, 1];
      wallP.push(xw, yz, z0, xw, a, z0, xw, b, z1, xw, yz, z0, xw, b, z1, xw, yz, z1);
      const f = 0.08, g = 0.5;
      wallC.push(...c0.map((x) => x * f), ...c0.map((x) => x * g), ...c1.map((x) => x * g), ...c0.map((x) => x * f), ...c1.map((x) => x * g), ...c1.map((x) => x * f));
    }
    const wg = new THREE.BufferGeometry(); wg.setAttribute('position', new THREE.Float32BufferAttribute(wallP, 3)); wg.setAttribute('color', new THREE.Float32BufferAttribute(wallC, 3));
    const wallM = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
    scene.add(new THREE.Mesh(wg, wallM));
    const sl = new THREE.BufferGeometry().setFromPoints(sp.map((b, i) => new THREE.Vector3(xw, ySp(b), zOf(i))));
    const slM = new THREE.LineBasicMaterial({ color: 0xb8d0ff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    scene.add(new THREE.Line(sl, slM));
    const zl = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(xw, yz, -D / 2), new THREE.Vector3(xw, yz, D / 2)]),
      new THREE.LineDashedMaterial({ color: 0x6f8fc8, dashSize: 0.3, gapSize: 0.2, transparent: true, opacity: 0 }));
    zl.computeLineDistances(); scene.add(zl);

    /* Fed decision days inside the window: scan lines across the surface */
    const f = r.fomc || {}, mv = {}; ((r.nq || {}).moves || []).forEach((m) => { mv[m.d] = m; });
    const d0 = rows[0][0], d1 = rows[n - 1][0];
    const fdays = (f.days || []).filter((d) => d >= d0 && d <= d1);
    const idxOf = (d) => { let lo = 0; for (let i = 0; i < n; i++) if (rows[i][0] <= d) lo = i; return lo; };
    const fedM = new THREE.LineBasicMaterial({ color: 0x8fb6ff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    const tags = [];
    fdays.forEach((d, k) => {
      const i = idxOf(d), z = zOf(i);
      const pts = []; for (let j = 0; j <= 40; j++) { const x = -W / 2 + j / 40 * W; pts.push(new THREE.Vector3(x, yOf(yAt(x, z).v) + 0.08, z)); }
      scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), fedM));
      const m = mv[d];
      if (k >= fdays.length - 3 && m) tags.push({ el: ctx.tag('<b>Fed ' + H.md(d) + '</b> <i>NQ ' + sgn(m.mv) + ' pts 2-4 PM</i>', '#8fb6ff', ''), p: new THREE.Vector3(-W / 2 - 0.2, yOf(rows[i][1]) + 0.3, z), hide: true });
    });

    /* labels: the key yields on today's curve, the wall, the back */
    const tc = (j, side) => tags.push({ el: ctx.tag('<b>' + MLAB[j] + '</b> <i>' + H.pts(L[1 + j], 2) + '%</i>', '#cfe2ff', side), p: cp[j].clone().add(new THREE.Vector3(0, 0.45, 0)), hide: true });
    tc(1, ''); tc(4, ''); tc(8, 'r'); tc(10, 'r');
    const s = r.summary || {};
    const st = (r.note && r.note.state) || (s.inverted ? 'inverted' : '');
    tags.push({ el: ctx.tag('<b>2s10s</b> <i>' + sbp(s.s210) + (st ? ' · ' + st : '') + '</i>', s.inverted ? '#ff5a64' : '#9cc2ff', 'r'), p: new THREE.Vector3(xw, ySp(sp[n - 1]) + 0.35, D / 2), hide: true });
    const rsum = (r.real || {}).summary;
    if (realT && rsum) tags.push({ el: ctx.tag('<b>Real 10Y</b> <i>' + H.pts(realT[2], 2) + '% · inflation ' + H.pts(rsum.be10, 2) + '%</i>', '#3fe0c5', ''), p: new THREE.Vector3(xOf(8), yOf(realT[2]) - 0.35, fz), hide: true });
    tags.push({ el: ctx.tag('<i>A year ago · ' + H.md(d0) + '</i>', '#7f9fd8', ''), p: new THREE.Vector3(-W / 2, yOf(rows[0][1]) + 0.3, -D / 2), hide: true });

    /* the redline cards: the latest statement's changed sentences, floating over the back of the surface */
    const narrow = (innerWidth / Math.max(1, innerHeight)) < 0.8;
    const changed = changedOf(f.red).slice(0, narrow ? 1 : 2);       // a phone: the biggest change only, clear of the top strips
    const cards = []; let yTop = narrow ? 1.6 : 6.8;
    if (!changed.length && f.latest) changed.push({ k: 'chg', w: [['=', 'No wording change in the Fed statement of ' + H.md(f.latest) + ' against ' + H.md(f.prev) + '.']] });
    changed.forEach((x, k) => {
      const cv = card(x.w, x.k, f.latest ? ('FED ' + H.md(f.latest) + ' VS ' + H.md(f.prev)).toUpperCase() : ''), sw = narrow ? 8.4 : 6.6, sh = sw / cv.a;
      const sp2 = new THREE.Sprite(new THREE.SpriteMaterial({ map: cv.t, transparent: true, opacity: 0, depthWrite: false, depthTest: false }));
      sp2.scale.set(sw, sh, 1); sp2.renderOrder = 10;
      /* where it floats, in the camera's own frame (right, up) from the target: always in view, above the surface */
      const base = new THREE.Vector3(narrow ? 0 : -9.4 + k * 0.5, yTop - sh / 2, 0); yTop -= sh + 0.3;          // biggest change on top, the rest below
      sp2.position.copy(base); scene.add(sp2); cards.push({ sp: sp2, base, k });
    });

    /* rising specks: a slow drift of light off the surface */
    const N = ctx.lite ? 90 : 200, rnd = H.rng(1010), ep = new Float32Array(N * 3), es = new Float32Array(N);
    for (let i = 0; i < N; i++) { ep[i * 3] = (rnd() - 0.5) * W; ep[i * 3 + 1] = rnd() * 7; ep[i * 3 + 2] = (rnd() - 0.5) * D; es[i] = 0.15 + rnd() * 0.4; }
    const eg = new THREE.BufferGeometry(); eg.setAttribute('position', new THREE.BufferAttribute(ep, 3));
    const em = new THREE.PointsMaterial({ size: 0.08, map: glow, color: 0x9cc2ff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    scene.add(new THREE.Points(eg, em));

    const TG = new THREE.Vector3(0.4, 2.6, 0.2), _r = new THREE.Vector3(), _u = new THREE.Vector3();
    return {
      scene, camera, target: TG, tags,
      fit: (a) => (a < 0.6 ? 1.45 : a < 0.8 ? 1.22 : a < 1.2 ? 1.0 : 0.8),
      shift: (a) => (a < 0.6 ? 0.3 : a < 0.8 ? 0.17 : 0),            // a tall phone: the front (today's tube) clears the taller sheet
      update(t, dt, cam) {
        U.uT.value = t; U.uA.value = H.ease(t / 1.2);
        U.uRev.value = H.lerp(-0.1, 1.12, H.ease(t / 3.0));
        const q = H.smooth(2.4, 3.4, t);
        TU.uA.value = q; beads.material.opacity = q; dropM.opacity = 0.32 * q;
        if (realM) { const qr = H.smooth(3.0, 4.0, t); realM.opacity = 0.95 * qr; curM.opacity = 0.75 * qr; } ghost.material.opacity = 0.55 * H.smooth(1.0, 2.0, t);
        wallM.opacity = 0.9 * H.smooth(1.5, 2.8, t); slM.opacity = H.smooth(1.5, 2.8, t); zl.material.opacity = 0.6 * H.smooth(1.5, 2.8, t);
        fedM.opacity = (0.35 + 0.25 * Math.sin(t * 1.7)) * H.smooth(2.6, 3.4, t);
        em.opacity = 0.6 * H.smooth(1, 3, t);
        const p = eg.attributes.position.array;
        if (dt) { for (let i = 0; i < N; i++) { p[i * 3 + 1] += es[i] * dt * 0.5; if (p[i * 3 + 1] > 7) p[i * 3 + 1] = 0; } eg.attributes.position.needsUpdate = true; }
        for (const c of cards) {
          const a = H.smooth(3.2 + c.k * 0.5, 4.2 + c.k * 0.5, t);
          c.sp.material.opacity = 0.95 * a;
          cam.updateMatrixWorld(); _r.setFromMatrixColumn(cam.matrixWorld, 0); _u.setFromMatrixColumn(cam.matrixWorld, 1);
          c.sp.position.copy(TG).addScaledVector(_r, c.base.x + Math.sin(t * 0.35 + c.k) * 0.25).addScaledVector(_u, c.base.y + Math.sin(t * 0.6 + c.k * 1.7) * 0.18 + (1 - a) * 0.8);
        }
        for (const g of tags) g.hide = t < 3.4;
      },
    };
  },
};
boot(hub);
