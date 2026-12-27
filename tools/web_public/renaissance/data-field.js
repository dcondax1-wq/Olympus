// THE FIELD OF THREADS (h-data 2026-12-25): the hero of renaissance/data.html. The Data film (tools/films/intros/data.py) ends on one thread of
// light per real NQ session; this is that field, alive: nq/threads.json (tools/threads_build.py), the newest day in front and the brightest.
// Each thread = how much NQ traded from 2:30 AM to 5 PM ET. walk(k) flies back to the day k sessions ago: newer threads pass the lens.
//   const F = field(canvas, data, { base: () => y px of the front thread, still }) -> null without WebGL2 (the page's still stays)
//   F.go(k)  F.jump(k)  F.at()  F.pick(x, y) -> k or -1  F.days  F.draws()  F.stop()
// One canvas, 120 instanced ribbons, a half-float target with two glows, the film's own colours. Sleeps off screen and under the film (OlyPerf.raf + HS.held).
const VS = `#version 300 es
precision highp float; precision highp sampler2D;
in vec2 a; in vec2 r; uniform sampler2D tex; uniform vec2 res; uniform vec4 pose; uniform float sel, t, film, bins, px, sweep, bead; out float v; out vec3 c;
float H(float x, float row) { x = clamp(x, 0., r.y - 1.); float i = floor(x), f = x - i; float p[4];
  for (int j = 0; j < 4; j++) p[j] = texelFetch(tex, ivec2(int(clamp(i + float(j) - 1., 0., r.y - 1.)), int(row)), 0).r * 1.275;
  float g = 1. - f, f2 = f * f, f3 = f2 * f; return (g * g * g * p[0] + (3. * f3 - 6. * f2 + 4.) * p[1] + (-3. * f3 + 3. * f2 + 3. * f + 1.) * p[2] + f3 * p[3]) / 6.; }
// the ribbon is as wide as it should be ACROSS the line but grows straight up and down, so it can never fold over itself at a sharp turn
vec2 at(float x, float s) { float u = x / (bins - 1.); return vec2(res.x * (.5 + (u - .5) * 1.04 * (1. + .22 * (1. - s)) * (1. + .5 * film) - (1. - s) * (.085 + .13 * film + .012 * sin(t * .23)) + .07 * film), pose.x + (pose.y - pose.x) * s - pose.z * s * H(x, r.x)); }
void main() {
  float k = r.x - sel, s = 1. / max(.12, 1. + k * pose.w), x = a.x * (r.y - 1.), h = H(x, r.x); vec2 P = at(x, s), T = normalize(at(x + .9, s) - at(x - .9, s));
  float on = exp(-k * k * 5.), gone = k < 0. ? exp(k * 1.5) : 1., soft = k < 0. ? 1. - k * 1.1 : 1.;
  float w = max(.62 / px, mix(.42 + .36 * s, 1.15, on)) * soft, e = mix(min(1., (.42 + .36 * s) * px / .62), 1., on) / soft;
  vec3 V = vec3(.36, .07, 1.), I = vec3(.13, .52, 1.); float g = smoothstep(.10, .62, h), q = smoothstep(.55, 1.05, h);
  vec3 land = mix(V * .55 + I * .25, I * 1.1 + .12, g) + q * q * vec3(.9, 1., 1.1), hot = mix(vec3(.62, .46, 1.35), vec3(1.05, 1.15, 1.5), smoothstep(.05, .6, h)) * 2.1;
  float fog = exp(-max(k, 0.) / 34.) * .92 + .08 * exp(-max(k, 0.) / 90.), near = smoothstep(0., 5., k), read = exp(-pow((r.x - sweep) / 3.2, 2.)), run = a.x - bead;
  c = mix(land * (.40 + .55 * smoothstep(.03, .5, h)) * fog * mix(.62, 1., near) * (1. + 1.2 * read), hot * (1. + 2.4 * (run < 0. ? exp(run * 26.) : exp(-run * 160.))), on) * e * gone;
  c *= smoothstep(0., .02, a.x) * (r.y < bins ? smoothstep(1., .985, a.x) : 1.); v = a.y * 3.2;
  P.y += a.y * w * 3.2 / max(T.x, .06); gl_Position = vec4(P.x / res.x * 2. - 1., 1. - P.y / res.y * 2., 0., gone < .02 ? 2. : 1.); if (gone < .02) gl_Position = vec4(2., 2., 2., 1.);
}`;
const FS = `#version 300 es
precision highp float; in float v; in vec3 c; out vec4 o; void main() { o = vec4(c * exp(-.5 * v * v), 1.); }`;
const QV = `#version 300 es
in vec2 a; out vec2 u; void main() { u = a * .5 + .5; gl_Position = vec4(a, 0., 1.); }`;
const BL = `#version 300 es
precision highp float; in vec2 u; uniform sampler2D s; uniform vec2 d; out vec4 o;
void main() { vec3 c = texture(s, u).rgb * .1964; float w[4] = float[4](.1748, .1210, .0655, .0405); for (int i = 0; i < 4; i++) { vec2 e = d * (float(i) * 2. + 1.45); c += (texture(s, u + e).rgb + texture(s, u - e).rgb) * w[i]; } o = vec4(c, 1.); }`;
const MX = `#version 300 es
precision highp float; in vec2 u; uniform sampler2D s, g1, g2; uniform float glow; out vec4 o;
float n(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
void main() { vec3 c = texture(s, u).rgb + glow * (texture(g1, u).rgb * .40 + texture(g2, u).rgb * .34); c = 1. - exp(-c * 1.25); c = pow(c, vec3(1. / 2.1)); o = vec4(c + (n(gl_FragCoord.xy) - .5) / 255., 1.); }`;

// a breath between the heavy steps, so no single one holds the page (a hidden tab has no frames: 60 ms is enough there)
const breath = () => new Promise((r) => { let done = false; const go = () => { if (!done) { done = true; r(); } }; requestAnimationFrame(() => setTimeout(go, 0)); setTimeout(go, 60); });

export async function field(cv, data, opt) {
  const P = window.OlyPerf, W = window, att = { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' };
  const g = P && P.gl ? P.gl(cv, att, 'webgl2') : cv.getContext('webgl2', att);
  if (!g || !g.texStorage2D) return null;
  const days = data.days.slice().reverse(), N = days.length, bins = data.bins, SEG = 600;             // newest first
  const prog = (vs, fs) => {
    const p = g.createProgram(); for (const [k, s] of [[g.VERTEX_SHADER, vs], [g.FRAGMENT_SHADER, fs]]) { const sh = g.createShader(k); g.shaderSource(sh, s); g.compileShader(sh); g.attachShader(p, sh); }
    g.bindAttribLocation(p, 0, 'a'); g.bindAttribLocation(p, 1, 'r'); g.linkProgram(p); return p;
  };
  const ready = (p) => {
    if (!g.getProgramParameter(p, g.LINK_STATUS)) throw new Error(g.getProgramInfoLog(p) || 'shader');
    const u = {}; for (let i = 0, n = g.getProgramParameter(p, g.ACTIVE_UNIFORMS); i < n; i++) { const a = g.getActiveUniform(p, i); u[a.name] = g.getUniformLocation(p, a.name); } return { p, u };
  };
  let line, blur, mix; const raw = []; for (const [v, f] of [[VS, FS], [QV, BL], [QV, MX]]) { raw.push(prog(v, f)); await breath(); }                       // the phone compiles them side by side; asked for only afterwards
  try { line = ready(raw[0]); await breath(); blur = ready(raw[1]); mix = ready(raw[2]); } catch (e) { return null; }
  await breath();
  const hf = !!(g.getExtension('EXT_color_buffer_float') || g.getExtension('EXT_color_buffer_half_float')); g.getExtension('OES_texture_float_linear');
  // the days as one small texture (a row each)
  const px = new Uint8Array(bins * N), H = days.map((d) => { const b = atob(d.t), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return a; });
  H.forEach((a, r) => px.set(a.subarray(0, bins), r * bins));
  const tex = g.createTexture(); g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, tex); g.pixelStorei(g.UNPACK_ALIGNMENT, 1); g.texImage2D(g.TEXTURE_2D, 0, g.R8, bins, N, 0, g.RED, g.UNSIGNED_BYTE, px);
  for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, g.NEAREST);
  const strip = new Float32Array((SEG + 1) * 4); for (let i = 0; i <= SEG; i++) strip.set([i / SEG, -1, i / SEG, 1], i * 4);
  const buf = (d) => { const b = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, b); g.bufferData(g.ARRAY_BUFFER, d, g.STATIC_DRAW); return b; };
  const vaL = g.createVertexArray(); g.bindVertexArray(vaL); buf(strip); g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
  buf(new Float32Array(days.flatMap((d, i) => [i, Math.min(d.n, bins)]))); g.enableVertexAttribArray(1); g.vertexAttribPointer(1, 2, g.FLOAT, false, 0, 0); g.vertexAttribDivisor(1, 1);
  const vaQ = g.createVertexArray(); g.bindVertexArray(vaQ); buf(new Float32Array([-1, -1, 3, -1, -1, 3])); g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
  let w = 0, h = 0, dpr = 1, T = [], sel = 0, goal = 0, base = 0, vel = 0, t = 0, film = 0, landing = 0, landed = null, drawn = 0, lost = false;
  const target = (tw, th) => {
    const x = g.createTexture(); g.bindTexture(g.TEXTURE_2D, x); if (hf) g.texImage2D(g.TEXTURE_2D, 0, g.RGBA16F, tw, th, 0, g.RGBA, g.HALF_FLOAT, null); else g.texImage2D(g.TEXTURE_2D, 0, g.RGBA8, tw, th, 0, g.RGBA, g.UNSIGNED_BYTE, null);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.LINEAR); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MAG_FILTER, g.LINEAR); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE);
    const f = g.createFramebuffer(); g.bindFramebuffer(g.FRAMEBUFFER, f); g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, x, 0); return { x, f, w: tw, h: th };
  };
  let stale = true;                                                                                  // measured only when the box changed, never every frame
  function size() {
    if (!stale) return; stale = false;
    const r = cv.parentElement.getBoundingClientRect(), d0 = Math.min(W.devicePixelRatio || 1, P && P.tier === 'lite' && !opt.sharp ? 2 : 3), d = r.width < 700 ? d0 : Math.max(1, Math.min(d0, Math.sqrt(5.2e6 / (r.width * r.height || 1))));   // a big screen: at most 5 million points, so it stays 60 a second
    if (!r.width || (r.width === w && r.height === h && d === dpr)) return;
    w = r.width; h = r.height; dpr = d; cv.width = Math.round(w * d); cv.height = Math.round(h * d);
    for (const o of T) { g.deleteTexture(o.x); g.deleteFramebuffer(o.f); }
    const q = (k) => [Math.max(1, Math.round(cv.width / k)), Math.max(1, Math.round(cv.height / k))];
    T = [target(cv.width, cv.height), target(...q(4)), target(...q(4)), target(...q(12)), target(...q(12))];
  }
  // film = 1: where the film's camera stands in its last lit picture (low in the frame, wide, the 9:30 crest right of the middle), 0: at home
  const mix1 = (a, b) => a + (b - a) * film, pose = () => [mix1(h * .225, h * .5), mix1(base, h * 1.46), mix1(Math.min(w < 700 ? 165 : 300, base * .46), h * .42), .055];
  const S = (k) => 1 / Math.max(.12, 1 + k * pose()[3]);
  function pass(p, to, src, set) {
    g.useProgram(p.p); g.bindFramebuffer(g.FRAMEBUFFER, to ? to.f : null); g.viewport(0, 0, to ? to.w : cv.width, to ? to.h : cv.height);
    src.forEach((x, i) => { g.activeTexture(g.TEXTURE0 + i); g.bindTexture(g.TEXTURE_2D, x); }); set(p.u); g.drawArrays(g.TRIANGLES, 0, 3);
  }
  function draw(dt) {
    if (lost) return; size(); if (!w) return;
    const b = opt.base(); base = base && dt ? base + (b - base) * (1 - Math.exp(-dt * 10)) : b;
    if (dt) { const a = 120 * (goal - sel) - 21 * vel; vel += a * dt; sel += vel * dt; if (Math.abs(goal - sel) < .002 && Math.abs(vel) < .01) { sel = goal; vel = 0; } } else { sel = goal; vel = 0; }
    if (landing) { landing = Math.max(0, landing - dt / .8); film = landing * landing * landing * (landing * (landing * 6 - 15) + 10); if (landing < .25 && landed) { landed(); landed = null; } }
    t += dt;
    g.bindFramebuffer(g.FRAMEBUFFER, T[0].f); g.viewport(0, 0, cv.width, cv.height); g.clearColor(0, 0, 0, 1); g.clear(g.COLOR_BUFFER_BIT);
    g.useProgram(line.p); const u = line.u; g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, tex); g.uniform1i(u.tex, 0); g.uniform2f(u.res, w, h); g.uniform4f(u.pose, ...pose());
    g.uniform1f(u.sel, sel); g.uniform1f(u.t, t); g.uniform1f(u.film, film); g.uniform1f(u.bins, bins); g.uniform1f(u.px, dpr); g.uniform1f(u.sweep, opt.still ? -99 : 125 - (t % 11) * 17); g.uniform1f(u.bead, opt.still ? -9 : (t % 6.5) / 4.6 - .05);
    g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE); g.bindVertexArray(vaL); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, (SEG + 1) * 2, N); g.disable(g.BLEND); g.bindVertexArray(vaQ);
    const bl = (to, from, x, y) => pass(blur, to, [from.x], (q) => { g.uniform1i(q.s, 0); g.uniform2f(q.d, x / from.w, y / from.h); });
    bl(T[1], T[0], 2, 0); bl(T[2], T[1], 0, 1); bl(T[1], T[2], 1, 0); bl(T[2], T[1], 0, 1); bl(T[3], T[2], 2, 0); bl(T[4], T[3], 0, 1); bl(T[3], T[4], 1, 0); bl(T[4], T[3], 0, 1);
    pass(mix, null, [T[0].x, T[2].x, T[4].x], (q) => { g.uniform1i(q.s, 0); g.uniform1i(q.g1, 1); g.uniform1i(q.g2, 2); g.uniform1f(q.glow, 1); });
    drawn++;
  }
  const clampK = (k) => Math.max(0, Math.min(N - 1, k));
  cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); lost = true; cv.style.opacity = '0'; });
  const held = () => !!(W.HS && HS.held());
  let stop = () => {};
  const api = {
    days, pose, at: () => sel, goal: () => goal, draws: () => drawn, redraw: () => draw(0),
    go(k) { goal = clampK(k); if (opt.still) draw(0); }, jump(k) { goal = sel = clampK(k); vel = 0; draw(0); },
    // the film hands over: stand where it ends, then land() moves the camera home in 0.8 s
    asFilm() { film = 1; draw(0); }, land(fn) { landed = fn || null; if (film) landing = 1; else if (fn) fn(); }, film: () => film,
    // where day k's thread is at x: the same picture as the shader's, for touch and for tests
    y(k, x) { const s = S(k - sel), [hor, b, hh] = pose(), u = (x / w - .5 - .07 * film + (1 - s) * (.085 + .13 * film + .012 * Math.sin(t * .23))) / (1.04 * (1 + .22 * (1 - s)) * (1 + .5 * film)) + .5, a = H[k], i = Math.round(u * (bins - 1)); return i < 0 || i >= a.length ? null : hor + (b - hor) * s - hh * s * a[i] / 200; },
    pick(x, y) { let best = -1, bd = 26; for (let k = Math.ceil(sel); k < N; k++) { const q = api.y(k, x); if (q == null) continue; const d = Math.abs(q - y); if (d < bd) { bd = d; best = k; } } return best; },
    stop: () => stop(),
  };
  draw(0);
  if (!opt.still) {
    if (P && P.raf) stop = P.raf((n, dt) => { if (!held()) draw(Math.min(.04, dt / 1000)); }, { el: cv }) || stop;
  }
  new ResizeObserver(() => { stale = true; draw(0); }).observe(cv.parentElement);
  return api;
}
