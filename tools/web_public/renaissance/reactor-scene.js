/* THE OCTOBER BACKGROUND of the reactor look (owner 2026-12-29: "our old reactor and OLD OLD background"). Rebuilt from the real pictures of his home of
 * October 2026 and what was left of its scene code: the wire globe as wide as the phone, three tilted orbits with their runners, arcs between cities of light,
 * the violet and rose dust in two clouds, soft discs of light, small stars, the wavy grid floor under it all. Own WebGL2, no library, no picture files.
 * While he works, `steps` { n, grow, turn, y, r, a, done, still } lights one eighth of a ring for each real step. While a voice is heard, `bands` (24, low to high) and `ear` [low, middle, high] shape the globe: nothing heard = the old picture.
 * Light only: it draws on nothing, so black stays black. The camera stands still: no sway, no gyro; only the globe turns and the floor runs.
 *   mountScene(host, before) -> null (no WebGL2) | { canvas, lost, draw(o), quality(0..2), destroy() }
 *   draw({ w, h, x, y, r, hy, t, dt, lvl, fade, floor, hot, state, phone, bands?, ear?, steps? })      all in CSS px: r = the globe's radius, hy = the floor's horizon; phone = his phone of October 7: a faint floor, fewer and larger soft lights */
const TAU = Math.PI * 2, mixc = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);
const INK = { violet: [.55, .30, .92], wire: [.84, .36, .94], pink: [.66, .22, .76], blue: [.47, .26, .80], rose: [.60, .22, .44], pale: [.90, .82, 1] }, RED = [1, .3, .43], THINK = [.42, .58, 1], NO3 = [0, 0, 0], NO24 = new Float32Array(24);
const HEAD = `#version 300 es
precision highp float; uniform vec2 uV; uniform vec3 uC; uniform float uT, uD;      // screen in CSS px, globe centre + radius, seconds, pixel ratio
const float TILT = .30, DIST = 5.6;
vec3 turn(vec3 p, float a){ float c = cos(a), s = sin(a); p = vec3(c * p.x + s * p.z, p.y, c * p.z - s * p.x); c = cos(TILT); s = sin(TILT); return vec3(p.x, c * p.y - s * p.z, s * p.y + c * p.z); }
vec3 see(vec3 p){ float k = sqrt(DIST * DIST - 1.) / (DIST - p.z); return vec3(uC.x + p.x * uC.z * k, uC.y - p.y * uC.z * k, p.z); }      // px, px, depth
vec4 clip(vec2 p){ return vec4(p.x / uV.x * 2. - 1., 1. - p.y / uV.y * 2., 0., 1.); }
`;
const FRAG = `#version 300 es
precision highp float; in vec4 vC; in float vE, vW; out vec4 o; void main(){ float d = abs(vE), l = 1. - smoothstep(vW - .5, vW + .5, d), g = exp(-d * d * .16) * .10; o = vec4(vC.rgb * vC.a * (l + g), 0.); }`;
const RIBBON = `void ribbon(vec2 a, vec2 b, vec4 ca, vec4 cb, float w){ vec2 d = b - a; float L = max(length(d), 1e-4); d /= L; vec2 n = vec2(-d.y, d.x); float r = 6.; vec2 q = (aQ.x < .5 ? a : b) + n * aQ.y * r; vE = aQ.y * r * uD; vW = w * uD; vC = aQ.x < .5 ? ca : cb; gl_Position = clip(q); }`;
/** lines on and round the globe: k.x = 0 the globe, 1..3 an orbit, 4 an arc; k.y = brightness, k.z = place along the line 0..1, k.w = its own number */
const LINE = HEAD + `in vec2 aQ; in vec3 aA, aB; in vec4 aK; uniform vec3 uMain, uAcc, uH; uniform float uSpin, uL, uB[24]; out vec4 vC; out float vE, vW; ${RIBBON}
vec3 sing(vec3 p){ if (uH.x + uH.y + uH.z < .002) return p; if (aK.x > .5 && aK.x < 3.5) { float a = atan(p.x, p.z); return p * (1. + .045 * uH.y * sin(a * 9. - uT * 6.)); }      // silent = the globe as it always was
  float h = clamp(.5 + asin(clamp(p.y / length(p), -1., 1.)) / 3.14159, 0., 1.) * 23., f = fract(h); int i = int(h); float b = mix(uB[i], uB[min(i + 1, 23)], f), w = sin(atan(p.z, p.x) * 6. + uT * 1.7); return p * (1. + b * (.045 + .05 * w * w)); }
vec4 ink(vec3 p, float z){ float rim = 1. - abs(z) * .75, back = z < 0. ? .42 : 1.; float k = aK.x;
  if (k < .5) return vec4(mix(uAcc, vec3(1.), .18 * pow(rim, 4.)), aK.y * back * (.40 + .50 * pow(rim, 3.)));
  float run = fract(aK.z - uT * (k > 3.5 ? .16 : k < 1.5 ? .11 : k < 2.5 ? -.08 : .06) + aK.w); if (k > 1.5 && k < 2.5) run = 1. - run;
  return vec4(mix(uMain, vec3(1.), k > 3.5 ? .1 : .35 * pow(run, 10.)), aK.y * back * (.10 + 1.1 * pow(run, 9.))); }
void main(){ float a = aK.x > .5 && aK.x < 3.5 ? 0. : uSpin; vec3 p = turn(sing(aA), a), q = turn(sing(aB), a); vec3 s = see(p), e = see(q); ribbon(s.xy, e.xy, ink(p, p.z), ink(q, q.z), .5); }`;
const FLOOR = HEAD + `in vec2 aQ; in vec3 aA, aB; in vec4 aK; uniform vec3 uAcc, uF; uniform float uRun, uL; out vec4 vC; out float vE, vW; ${RIBBON}
float hill(vec2 p){ return .03 * sin(p.x * 1.15 + p.y * .55) + .022 * sin(p.x * 2.1 - p.y * .8 + 1.7) + .02 * sin(p.y * 1.7 + p.x * .4) + .06 * uL * sin(p.y * 3. - uT * 5.); }
vec3 at(vec3 g){ float z = g.z - fract(uRun) * STEP * g.y, x = g.x, w = z + uRun * STEP; float amp = smoothstep(.3, 3.4, abs(x)) * 3.5 + .36; vec2 s = vec2(uF.x + x * uF.z / z, uF.y + (.5 - hill(vec2(x, w)) * amp) * uF.z / z); return vec3(s, z); }
void main(){ vec3 s = at(aA), e = at(aB); float a = smoothstep(12.5, 4., s.z) * smoothstep(.75, 1.7, s.z), b = smoothstep(12.5, 4., e.z) * smoothstep(.75, 1.7, e.z); ribbon(s.xy, e.xy, vec4(uAcc, a * aK.y), vec4(uAcc, b * aK.y), .45); }`.replace(/STEP/g, '.42');
/** THE RING OF HIS STEPS: one eighth of it for each thing he really did, the newest in front. uR = its height, its radius, how far it is turned, its light; uS = how many, how far the newest is drawn, 1 = all done, 1 = it moves */
const STEPS = HEAD + `in vec2 aQ; uniform vec4 uR; out vec3 vS; void main(){ float a = (float(gl_InstanceID) + aQ.x) / 128. * 6.283185 - 3.141593, r = uR.y * (1. + (aQ.y * .5) * .15); vec3 p = turn(vec3(sin(a) * r, uR.x, cos(a) * r), 0.); vS = vec3(a / .785398 + uR.z, aQ.y * .5 + .5, p.z); gl_Position = clip(see(p).xy); }`;
const STEPF = `#version 300 es
precision highp float; in vec3 vS; uniform vec4 uR, uS; uniform vec3 uAcc, uMain; uniform float uT; out vec4 o; float ln(float x, float w, float f){ return 1. - smoothstep(w, w + f * 1.3, abs(x)); }
void main(){ float fs = fwidth(vS.x), fv = fwidth(vS.y), i = floor(vS.x), x = (vS.x - i - .03) / .94, v = vS.y, age = mod(uS.x - 1. - i + 16., 8.), on = step(age, min(uS.x, 8.) - .5), now = step(age, .5) * (1. - uS.z), fx = fs / .94, in1 = smoothstep(-fx, fx, x) * smoothstep(1. + fx, 1. - fx, x);
  float band = smoothstep(.30 - fv, .30 + fv, v) * smoothstep(.64 + fv, .64 - fv, v), rail = ln(v - .30, .006, fv) + ln(v - .64, .006, fv), tick = ln(fract(x * 12. + .5) - .5, .05, fx * 12.) * step(.74, v) * step(v, .86) * in1, a = (ln(v - .97, .004, fv) * .5 + ln(v - .04, .004, fv) * .35) * .55 + tick * .16;
  vec3 c = uAcc * a; float fill = smoothstep(uS.y + fx, uS.y - fx, x), head = exp(-pow((x - uS.y) * 22., 2.)) * step(uS.y, .995), run = uS.w * step(.995, uS.y) * exp(-pow((x - fract(uT * .5) * 1.3 + .15) * 7., 2.)), last = exp(-age * .42);
  c += uMain * rail * in1 * mix(.22, 1.1, on) + mix(uMain, vec3(.92, .88, 1.), .30 * last) * band * in1 * on * mix(.34 + .42 * last, (.62 + .9 * run) * fill + 1.6 * head, now) + uAcc * tick * on * .8;
  c += vec3(.95, .92, 1.) * on * in1 * band * ln(x - .5, .012, fx) * .9; o = vec4(c * uR.w * mix(.22, 1., smoothstep(-.7, .35, vS.z)), 0.); }`;
/** aP = place, aS = size px, softness 0..1, phase; aK = kind (0 star, 1 dust round the globe, 2 a disc of light, 3 a light on the globe), ink */
const DOTS = HEAD + `in vec3 aP, aS; in vec2 aK; uniform vec3 uInk[5], uH; uniform float uSpin, uL, uMax, uPh; out vec4 vC; out vec2 vS;
void main(){ vec2 p; float a = 1., s = aS.x, k = aK.x; vec3 c = uInk[int(aK.y + .5)]; vec2 sway = vec2(sin(uT * .06 + aS.z * 6.28), cos(uT * .05 + aS.z * 9.)) ;
  if (k < .5) { p = aP.xy * uV + sway * 3.; a = .35 + .65 * aP.z; a *= .75 + .25 * sin(uT * (.5 + aS.z) + aS.z * 40.); }
  else if (k < 1.5) { p = uC.xy + aP.xy * uC.z * (1. + .06 * uH.x * (.5 + aS.z)) + sway * (5. + 9. * aS.y); a = .54 * (1. - .45 * aS.y) * (1. + .5 * uH.x); }
  else if (k < 2.5) { p = aP.xy * uV + sway * 14.; a = aP.z; s *= clamp(uV.x / 402., 1., 1.8); if (uPh > .5) { float low = smoothstep(.45, .7, aP.y); s *= 1.75; a *= aS.y > .5 ? 1.5 : aS.z < mix(.44, .2, low) ? mix(.70, .5, low) : 0.; } }
  else { vec3 q = turn(aP, uSpin); vec3 e = see(q); p = e.xy; a = (q.z < 0. ? .25 : .95) * (1. + uH.z); s *= 1. + 1.5 * uH.z * (.3 + aS.z); }
  vC = vec4(c * a, k); vS = aS.yz; gl_Position = clip(p); gl_PointSize = min(uMax, s * uD); }`;
const DOTF = `#version 300 es
precision highp float; in vec4 vC; in vec2 vS; out vec4 o; void main(){ float d = length(gl_PointCoord - .5) * 2., a; if (d > 1.) discard;
  if (vC.a > 1.5 && vC.a < 2.5) { a = vS.x > .5 ? .17 * pow(1. - d, 1.6) : smoothstep(1., .84, d) * (.13 + .06 * smoothstep(.5, .9, d)); } else { float soft = pow(1. - d, 2.), hard = smoothstep(.55, .2, d) + soft * .5; a = mix(hard, soft * .62, clamp(vS.x * 1.6, 0., 1.)); }
  o = vec4(vC.rgb * a, 0.); }`;

export function mountScene(host, before) {
  const cv = document.createElement('canvas'); cv.className = 'rx-sky'; cv.setAttribute('aria-hidden', 'true'); let g = null, lost = false, P = null, q = 2, spin = .6, run = 0, dead = false; const tone = { a: INK.wire, m: INK.violet };
  try { g = cv.getContext('webgl2', { alpha: true, antialias: false, depth: false, stencil: false, premultipliedAlpha: true, powerPreference: 'high-performance' }); } catch (_) { g = null; } if (!g) return null;
  let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, bell = () => (rnd() + rnd() + rnd() + rnd() - 2) / 1.15;
  const prog = (v, f) => { const p = g.createProgram(); for (const [t, s] of [[g.VERTEX_SHADER, v], [g.FRAGMENT_SHADER, f]]) { const h = g.createShader(t); g.shaderSource(h, s); g.compileShader(h); if (!g.getShaderParameter(h, g.COMPILE_STATUS) && !g.isContextLost()) throw new Error(g.getShaderInfoLog(h)); g.attachShader(p, h); g.deleteShader(h); } g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS) && !g.isContextLost()) throw new Error(g.getProgramInfoLog(p)); const u = {}; return { p, u: (n) => (n in u ? u[n] : (u[n] = g.getUniformLocation(p, n))) }; };
  const put = (vao, p, data, list, stride, inst) => { g.bindVertexArray(vao); g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array(data), g.STATIC_DRAW); let o = 0; for (const [n, k] of list) { const l = g.getAttribLocation(p, n); if (l >= 0) { g.enableVertexAttribArray(l); g.vertexAttribPointer(l, k, g.FLOAT, false, stride * 4, o * 4); if (inst) g.vertexAttribDivisor(l, 1); } o += k; } };
  const seg = [['aA', 3], ['aB', 3], ['aK', 4]], quad = [0, -1, 1, -1, 0, 1, 1, 1];
  const ribbons = (p, d) => { const vao = g.createVertexArray(); put(vao, p.p, quad, [['aQ', 2]], 2); put(vao, p.p, d, seg, 10, true); return { p, vao, n: d.length / 10 }; };
  function globe() {
    const d = [], line = (f, n, k, al, w) => { for (let i = 0; i < n; i++) d.push(...f(i / n), ...f((i + 1) / n), k, al, i / n, w || 0); }, on = (a, b) => [Math.sin(a) * Math.cos(b), Math.cos(a), Math.sin(a) * Math.sin(b)];
    for (let i = 0; i < 8; i++) line((u) => on(u * TAU, i / 8 * Math.PI), 84, 0, .62); for (let i = 1; i < 9; i++) line((u) => on(i / 9 * Math.PI, u * TAU), 84, 0, i % 2 ? .62 : .5);
    [[1.3, 1.2, .1], [1.46, .55, .8], [1.64, -.9, -.4]].forEach(([r, x, z], i) => line((u) => { const a = u * TAU, X = Math.cos(a) * r, Z = Math.sin(a) * r, y1 = -Z * Math.sin(x), z1 = Z * Math.cos(x); return [X * Math.cos(z) - y1 * Math.sin(z), X * Math.sin(z) + y1 * Math.cos(z), z1]; }, 110, i + 1, .42, i * .37));
    const city = Array.from({ length: 90 }, () => { const z = rnd() * 1.8 - .9, a = rnd() * TAU, s = Math.sqrt(1 - z * z); return [s * Math.cos(a), z, s * Math.sin(a)]; });
    for (let i = 0; i < 12; i++) { const a = city[i * 3], b = city[i * 3 + 7], w = Math.acos(Math.max(-1, Math.min(1, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]))); if (w < .4 || w > 2.4) continue; line((u) => { const s = Math.sin(w), p = Math.sin((1 - u) * w) / s, r = Math.sin(u * w) / s, up = 1 + .22 * Math.sin(u * Math.PI); return a.map((v, j) => (v * p + b[j] * r) * up); }, 26, 4, .75, rnd()); }
    return { d, city };
  }
  function floor() { const d = []; for (let i = 0; i < 28; i++) for (let j = -30; j < 30; j++) d.push(j * .4, 1, 1 + i * .42, (j + 1) * .4, 1, 1 + i * .42, 0, .62, 0, 0); for (let i = -13; i <= 13; i++) for (let j = 0; j < 46; j++) d.push(i * .62, 0, .8 + j * .255, i * .62, 0, .8 + (j + 1) * .255, 0, i ? .6 : .9, 0, 0); return d; }
  function dots(city) {
    const d = [], ink = () => [0, 0, 0, 0, 1, 2, 2, 3, 3][Math.floor(rnd() * 9)]; let one = 0;
    for (let i = 0; i < 118; i++) { const c = [0, 2, 1, 0, 1, 2, 4][i % 7]; d.push(rnd(), .01 + .98 * rnd(), (.55 + .85 * rnd() * rnd()) * (c === 4 ? .32 : 1), 9 + 42 * rnd() * rnd(), 0, rnd(), 2, c); } for (const [x, y, a, z, c] of [[.06, .03, 1, 150, 0], [.24, .02, .9, 130, 0], [.36, .10, .8, 110, 2], [.66, .05, .7, 130, 1], [.93, .06, .8, 150, 0], [.45, .84, 1.1, 130, 2], [.58, .92, .9, 120, 1], [.68, .78, .8, 110, 0], [.02, .9, .8, 150, 0], [.97, .72, .7, 140, 0]]) d.push(x, y, a, z, 1, rnd(), 2, c); for (const c of city) d.push(...c, 3 + 3 * rnd(), .3, rnd(), 3, rnd() < .75 ? 0 : 4); one = d.length / 8;
    const few = [], n = 2600; for (let i = 0; i < n; i++) { if (i % 11 === 0) { few.push(rnd(), rnd(), rnd() * .7, 1.5 + 1.9 * rnd() * rnd(), .15, rnd(), 0, rnd() < .6 ? 4 : ink()); continue; } const side = rnd() < .5 ? -1 : 1, far = rnd(), x = side * (.84 + .46 * bell() + .34 * far * far), y = .22 * side + .62 * bell() - .3 * far * far, soft = .25 + .75 * Math.pow(rnd(), .9); few.push(x, y, bell(), 6 + 27 * soft * soft, soft, rnd(), 1, ink()); }
    return { d: d.concat(few), one, n };
  }
  function build() {
    const L = prog(LINE, FRAG), F = prog(FLOOR, FRAG), D = prog(DOTS, DOTF), G = globe(), a = dots(G.city), vao = g.createVertexArray(); put(vao, D.p, a.d, [['aP', 3], ['aS', 3], ['aK', 2]], 8);
    const St = prog(STEPS, STEPF), sv = g.createVertexArray(); put(sv, St.p, quad, [['aQ', 2]], 2); P = { steps: { p: St, vao: sv }, line: ribbons(L, G.d), floor: ribbons(F, floor()), dots: { p: D, vao, one: a.one, n: a.n }, max: g.getParameter(g.ALIASED_POINT_SIZE_RANGE)[1] }; g.disable(g.DEPTH_TEST); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE); g.clearColor(0, 0, 0, 0);
  }
  try { build(); } catch (e) { console.warn('reactor background: ' + e.message); const x = g.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); return null; }
  const gone = (e) => { e.preventDefault(); lost = true; }, back = () => { if (dead) return; try { build(); lost = false; } catch (_) { lost = true; } }; cv.addEventListener('webglcontextlost', gone); cv.addEventListener('webglcontextrestored', back); host.insertBefore(cv, before || null);
  return {
    canvas: cv, get lost() { return lost; }, quality(v) { q = Math.max(0, Math.min(2, v)); }, get level() { return q; },
    draw(o) {
      if (lost || dead) return false; const dpr = Math.min([1, 1.5, 2][q], window.devicePixelRatio || 1), W = Math.round(o.w * dpr), H = Math.round(o.h * dpr); if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
      const think = o.state === 'think', k = 1 - Math.exp(-(o.dt || .03) * 6), red = o.state === 'listen' || o.state === 'alert'; spin += (o.dt || 0) * (.06 + (think ? .8 : 0) + .25 * o.lvl); run += (o.dt || 0) * (.35 + (think ? 5 : 0) + 1.2 * o.lvl);
      tone.a = mixc(tone.a, red ? RED : think ? THINK : INK.wire, o.dt ? k : 1); tone.m = mixc(tone.m, red ? RED : think ? THINK : INK.violet, o.dt ? k : 1);
      g.viewport(0, 0, W, H); g.clear(g.COLOR_BUFFER_BIT); const f = o.fade * (.9 + .25 * o.lvl), up = (c, m) => c.map((v) => v * m), use = (p) => { g.useProgram(p.p); g.uniform2f(p.u('uV'), o.w, o.h); g.uniform3f(p.u('uC'), o.x, o.y, o.r); g.uniform1f(p.u('uT'), o.t % 7200); g.uniform1f(p.u('uD'), dpr); g.uniform1f(p.u('uL'), o.lvl); }, hear = (p) => { g.uniform3fv(p.u('uH'), o.ear || NO3); const u = p.u('uB[0]'); if (u) g.uniform1fv(u, o.bands || NO24); };
      const D = P.dots; use(D.p); hear(D.p); g.uniform3fv(D.p.u('uInk[0]'), [INK.violet, INK.rose, INK.pink, INK.blue, INK.pale].flatMap((c) => up(red ? mixc(c, RED, .5) : think ? mixc(c, THINK, .45) : c, .3 + .7 * o.fade))); g.uniform1f(D.p.u('uSpin'), spin); g.uniform1f(D.p.u('uMax'), P.max); g.uniform1f(D.p.u('uPh'), o.phone ? 1 : 0); g.bindVertexArray(D.vao); g.drawArrays(g.POINTS, 0, D.one + Math.round(D.n * [.5, .7, .7][q] * (o.w < 700 ? .5 : 1)));
      if (o.floor > .02) { const F = P.floor; use(F.p); g.uniform3fv(F.p.u('uAcc'), up(mixc(tone.a, tone.m, .12), (o.phone ? .27 : o.w > 1000 ? .5 : .95) * o.floor)); g.uniform3f(F.p.u('uF'), o.w / 2, o.hy, Math.max(520, o.h * .84)); g.uniform1f(F.p.u('uRun'), run); g.bindVertexArray(F.vao); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, F.n); }
      if (f > .02) { const L = P.line; use(L.p); hear(L.p); g.uniform3fv(L.p.u('uMain'), up(tone.m, .9 * f)); g.uniform3fv(L.p.u('uAcc'), up(o.phone ? mixc(tone.a, tone.m, .12) : tone.a, (o.phone ? .72 : o.w > 1000 ? 1.25 : 1) * f)); g.uniform1f(L.p.u('uSpin'), spin); g.bindVertexArray(L.vao); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, L.n); }
      const s = o.steps; if (s && s.a > .01) { const Q = P.steps; use(Q.p); g.uniform4f(Q.p.u('uR'), s.y, s.r, s.turn, s.a); g.uniform4f(Q.p.u('uS'), s.n, s.grow, s.done ? 1 : 0, s.still ? 0 : 1); g.uniform3fv(Q.p.u('uMain'), up(mixc(INK.violet, THINK, .35), 1.5)); g.uniform3fv(Q.p.u('uAcc'), up(mixc(INK.pale, THINK, .4), 1)); g.bindVertexArray(Q.vao); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, 128); }
      return true;
    },
    destroy() { if (dead) return; dead = true; cv.removeEventListener('webglcontextlost', gone); cv.removeEventListener('webglcontextrestored', back); const x = g.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); cv.remove(); },
  };
}
