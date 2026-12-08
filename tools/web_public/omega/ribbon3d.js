// 3D market ribbon for Titan (night-omega-trade2 2026-12-08; directive §38). The SAME published bars as the flat chart, drawn as
// real OHLC candles in depth (gold up, violet down, as on the flat chart). Plain WebGL, no library, no network. Loaded only when the
// owner turns 3D on (tier 'full', Immersive); it draws on demand (no endless loop) and gives up cleanly -> the 2D chart stays.
// ribbon(canvas, {onLost}) -> null when WebGL is not available, else { set({bars}), draw(), reset(), destroy() }.

const VS = `attribute vec3 p; attribute vec3 nm; attribute vec3 c; uniform mat4 mvp; uniform mat4 rot; varying vec3 vc; varying float vl;
void main() { gl_Position = mvp * vec4(p, 1.0); vec3 n = normalize((rot * vec4(nm, 0.0)).xyz); vl = max(dot(n, normalize(vec3(0.35, 0.8, 0.6))), 0.0); vc = c; }`;
const FS = `precision mediump float; varying vec3 vc; varying float vl; uniform float lit; uniform float alpha;
void main() { vec3 col = lit > 0.5 ? vc * (0.38 + 0.72 * vl) : vc; gl_FragColor = vec4(col, alpha); }`;

const UP = [0.945, 0.757, 0.294], DOWN = [0.616, 0.349, 0.933], WICK_UP = [0.78, 0.62, 0.25], WICK_DOWN = [0.52, 0.32, 0.78], GRID = [0.40, 0.78, 0.98], RIB = [0.47, 0.86, 1.0];

function mul(a, b) {
  const o = new Float32Array(16);
  for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + j] * b[i * 4 + k]; o[i * 4 + j] = s; }
  return o;
}
const persp = (fy, asp, n, f) => { const t = 1 / Math.tan(fy / 2); return new Float32Array([t / asp, 0, 0, 0, 0, t, 0, 0, 0, 0, (f + n) / (n - f), -1, 0, 0, (2 * f * n) / (n - f), 0]); };
const rotY = (a) => new Float32Array([Math.cos(a), 0, -Math.sin(a), 0, 0, 1, 0, 0, Math.sin(a), 0, Math.cos(a), 0, 0, 0, 0, 1]);
const rotX = (a) => new Float32Array([1, 0, 0, 0, 0, Math.cos(a), Math.sin(a), 0, 0, -Math.sin(a), Math.cos(a), 0, 0, 0, 0, 1]);
const trans = (x, y, z) => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1]);

/** one box (x0..x1, y0..y1, z0..z1) as 12 triangles with face normals, into arrays */
function box(P, N, C, x0, x1, y0, y1, z0, z1, col) {
  const F = [
    [[0, 0, 1], [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]]], [[0, 0, -1], [[x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0]]],
    [[0, 1, 0], [[x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0]]], [[0, -1, 0], [[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]]],
    [[1, 0, 0], [[x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1]]], [[-1, 0, 0], [[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]]],
  ];
  for (const [n, q] of F) for (const i of [0, 1, 2, 0, 2, 3]) { P.push(...q[i]); N.push(...n); C.push(...col); }
}

export function ribbon(canvas, opts) {
  const O = opts || {};
  const P = typeof window !== 'undefined' ? window.OlyPerf : null;
  let gl = null;
  try { gl = P && P.gl ? P.gl(canvas, { antialias: true, alpha: true, premultipliedAlpha: false }, 'webgl') : canvas.getContext('webgl', { antialias: true, alpha: true }); } catch (e) { gl = null; }
  if (!gl) return null;
  const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return gl.getShaderParameter(s, gl.COMPILE_STATUS) ? s : null; };
  const vs = sh(gl.VERTEX_SHADER, VS), fs = sh(gl.FRAGMENT_SHADER, FS);
  if (!vs || !fs) return null;
  const pr = gl.createProgram(); gl.attachShader(pr, vs); gl.attachShader(pr, fs); gl.linkProgram(pr);
  if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return null;
  const A = { p: gl.getAttribLocation(pr, 'p'), nm: gl.getAttribLocation(pr, 'nm'), c: gl.getAttribLocation(pr, 'c') };
  const U = { mvp: gl.getUniformLocation(pr, 'mvp'), rot: gl.getUniformLocation(pr, 'rot'), lit: gl.getUniformLocation(pr, 'lit'), alpha: gl.getUniformLocation(pr, 'alpha') };
  const nb = () => [gl.createBuffer(), gl.createBuffer(), gl.createBuffer()];
  const buf = { tri: nb(), lin: nb(), rib: nb() };
  const S = { nTri: 0, nLin: 0, nRib: 0, yaw: -0.42, pitch: 0.26, dist: 4.3, lost: false, alive: true, queued: false };
  const DEF = { yaw: -0.42, pitch: 0.26 };

  const upload = (b, arrs) => arrs.forEach((a, i) => { gl.bindBuffer(gl.ARRAY_BUFFER, b[i]); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(a), gl.STATIC_DRAW); });

  function set(o) {
    const bars = (o && Array.isArray(o.bars) ? o.bars : []).filter((b) => Array.isArray(b) && b.length >= 5 && b.slice(1, 5).every((x) => Number.isFinite(x)));
    const Pt = [], Nt = [], Ct = [], Pl = [], Nl = [], Cl = [], Pr = [], Nr = [], Cr = [];
    if (bars.length) {
      const lo = Math.min(...bars.map((b) => b[3])), hi = Math.max(...bars.map((b) => b[2])), span = hi - lo || 1;
      const n = bars.length, W = 3.4, s = W / n, Y = (p) => ((p - lo) / span) * 1.3 - 0.55, floor = -0.62;
      bars.forEach((b, i) => {
        const x = -W / 2 + s * (i + 0.5), up = b[4] >= b[1];
        const y0 = Y(Math.min(b[1], b[4])), y1 = Math.max(Y(Math.max(b[1], b[4])), y0 + 0.006);
        box(Pt, Nt, Ct, x - s * 0.36, x + s * 0.36, y0, y1, -0.09, 0.09, up ? UP : DOWN);
        const ww = Math.max(s * 0.07, 0.004);
        box(Pt, Nt, Ct, x - ww, x + ww, Y(b[3]), Math.max(Y(b[2]), Y(b[3]) + 0.004), -0.035, 0.035, up ? WICK_UP : WICK_DOWN);
      });
      // the ribbon: a translucent band through the closes, wider than the candles (the 'market ribbon')
      const D = 0.3, xs = bars.map((b, i) => -W / 2 + s * (i + 0.5)), ys = bars.map((b) => Y(b[4]));
      for (let i = 0; i + 1 < n; i++) {
        const a0 = [xs[i], ys[i], -D], a1 = [xs[i + 1], ys[i + 1], -D], b1 = [xs[i + 1], ys[i + 1], D], b0 = [xs[i], ys[i], D];
        const dx = xs[i + 1] - xs[i], dy = ys[i + 1] - ys[i], len = Math.hypot(dx, dy) || 1, nrm = [-dy / len, dx / len, 0];
        for (const v of [a0, a1, b1, a0, b1, b0]) { Pr.push(...v); Nr.push(...nrm); Cr.push(...RIB); }
        for (const [p0, p1] of [[a0, a1], [b0, b1]]) { Pl.push(...p0, ...p1); Nl.push(0, 1, 0, 0, 1, 0); Cl.push(...RIB, ...RIB); }   // the ribbon's two edges
      }
      // a floor grid for depth: lines along time at 3 depths, and across at every ~12th bar
      const L = (a, b2) => { Pl.push(...a, ...b2); Nl.push(0, 1, 0, 0, 1, 0); Cl.push(...GRID, ...GRID); };
      for (const z of [-0.45, 0, 0.45]) L([-W / 2, floor, z], [W / 2, floor, z]);
      const step = Math.max(1, Math.round(n / 8));
      for (let i = 0; i <= n; i += step) { const x = -W / 2 + s * i; L([x, floor, -0.45], [x, floor, 0.45]); }
    }
    upload(buf.tri, [Pt, Nt, Ct]); upload(buf.lin, [Pl, Nl, Cl]); upload(buf.rib, [Pr, Nr, Cr]);
    S.nTri = Pt.length / 3; S.nLin = Pl.length / 3; S.nRib = Pr.length / 3;
    draw();
  }

  function frame() {
    S.queued = false;
    if (!S.alive || S.lost) return;
    const dpr = P && P.dpr ? P.dpr() : Math.min(2, window.devicePixelRatio || 1);
    const w = Math.max(1, Math.round(canvas.clientWidth * dpr)), h = Math.max(1, Math.round(canvas.clientHeight * dpr));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    gl.viewport(0, 0, w, h);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(pr);
    const rot = mul(rotX(S.pitch), rotY(S.yaw));
    const mvp = mul(persp(0.62, w / h, 0.1, 30), mul(trans(0, -0.02, -S.dist), rot));
    gl.uniformMatrix4fv(U.mvp, false, mvp); gl.uniformMatrix4fv(U.rot, false, rot);
    const bind = (b) => [[A.p, 3], [A.nm, 3], [A.c, 3]].forEach(([loc, k], i) => { if (loc < 0) return; gl.bindBuffer(gl.ARRAY_BUFFER, b[i]); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, k, gl.FLOAT, false, 0, 0); });
    gl.depthMask(true);
    if (S.nLin) { bind(buf.lin); gl.uniform1f(U.lit, 0); gl.uniform1f(U.alpha, 0.6); gl.drawArrays(gl.LINES, 0, S.nLin); }
    if (S.nTri) { bind(buf.tri); gl.uniform1f(U.lit, 1); gl.uniform1f(U.alpha, 1); gl.drawArrays(gl.TRIANGLES, 0, S.nTri); }
    if (S.nRib) { gl.depthMask(false); bind(buf.rib); gl.uniform1f(U.lit, 1); gl.uniform1f(U.alpha, 0.4); gl.drawArrays(gl.TRIANGLES, 0, S.nRib); gl.depthMask(true); }
  }
  function draw() {
    if (S.queued) return; S.queued = true;
    if (P && P.frame) P.frame(frame, canvas); else requestAnimationFrame(frame);
  }

  // turning: drag sideways (the page still scrolls up and down: touch-action pan-y); a mouse also tilts; double tap = reset
  let drag = null, lastTap = 0;
  const down = (e) => { drag = { x: e.clientX, y: e.clientY, yaw: S.yaw, pitch: S.pitch, mouse: e.pointerType === 'mouse' }; try { canvas.setPointerCapture(e.pointerId); } catch (x) { /* */ } };
  const move = (e) => {
    if (!drag) return;
    S.yaw = drag.yaw + (e.clientX - drag.x) * 0.009;
    S.yaw = Math.max(-1.35, Math.min(1.35, S.yaw));
    if (drag.mouse) S.pitch = Math.max(0.05, Math.min(1.1, drag.pitch + (e.clientY - drag.y) * 0.006));
    draw();
  };
  const up = () => { drag = null; const t = Date.now(); if (t - lastTap < 320) reset(); lastTap = t; };
  canvas.addEventListener('pointerdown', down); canvas.addEventListener('pointermove', move);
  canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', () => { drag = null; });
  const onLost = (e) => { e.preventDefault(); S.lost = true; if (typeof O.onLost === 'function') O.onLost(); };
  canvas.addEventListener('webglcontextlost', onLost);
  const onResize = () => draw();
  window.addEventListener('resize', onResize);

  function reset() { S.yaw = DEF.yaw; S.pitch = DEF.pitch; draw(); }
  function destroy() {
    S.alive = false;
    canvas.removeEventListener('pointerdown', down); canvas.removeEventListener('pointermove', move); canvas.removeEventListener('pointerup', up);
    canvas.removeEventListener('webglcontextlost', onLost); window.removeEventListener('resize', onResize);
    try { const ext = gl.getExtension('WEBGL_lose_context'); if (ext) ext.loseContext(); } catch (e) { /* gone */ }
  }
  return { set, draw, reset, destroy, state: () => ({ yaw: S.yaw, pitch: S.pitch, tri: S.nTri, lost: S.lost }) };
}
