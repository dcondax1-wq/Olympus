/* A very small 3D engine for the sample sites (raw WebGL2, no library, about 9 kB): solid shapes, one sun with soft shadows, metal and
 * matte, one picture on the ground or on a face. make(canvas) returns null without WebGL2: the page then keeps its still picture.
 *   const g = make(canvas); const box = g.mesh(boxGeo()); g.draw({ items: [{ g: box, m: trs([x,y,z],[sx,sy,sz]), c: rgb('#aabbcc'), r: .6, k: 0, t: 0, e: 0 }], eye, at, fov, sun, bg, ... })
 * r rough 0..1, k metal 0 / 1, t 1 = paint the picture on the face (x = +-1), 2 = the flat ground: the page's colour, the shadow and the ground picture, e = own light */
export const rgb = h => [1, 3, 5].map(i => Math.pow(parseInt(h.slice(i, i + 2), 16) / 255, 2.2));
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = a => { const l = Math.hypot(...a) || 1; return a.map(v => v / l); };
export function mul(a, b) { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; }
/* place, size, turn (x, then y, then z, radians) */
export function trs(p, s, rx = 0, ry = 0, rz = 0) {
  const a = Math.cos(rx), b = Math.sin(rx), c = Math.cos(ry), d = Math.sin(ry), e = Math.cos(rz), f = Math.sin(rz);
  return [e * c * s[0], f * c * s[0], -d * s[0], 0, (e * d * b - f * a) * s[1], (f * d * b + e * a) * s[1], c * b * s[1], 0, (e * d * a + f * b) * s[2], (f * d * a - e * b) * s[2], c * a * s[2], 0, p[0], p[1], p[2], 1];
}
const look = (e, a, u = [0, 1, 0]) => { const z = unit(sub(e, a)), x = unit(cross(u, z)), y = cross(z, x); return [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, e), -dot(y, e), -dot(z, e), 1]; };
const persp = (f, as, n, r) => { const t = 1 / Math.tan(f * Math.PI / 360); return [t / as, 0, 0, 0, 0, t, 0, 0, 0, 0, (r + n) / (n - r), -1, 0, 0, 2 * r * n / (n - r), 0]; };
const ortho = (s, n, r) => [1 / s, 0, 0, 0, 0, 1 / s, 0, 0, 0, 0, 2 / (n - r), 0, 0, 0, (r + n) / (n - r), 1];

/* shapes: flat arrays of [x y z nx ny nz], triangles. Unit box with a small bevel catches the light on its edges */
export function boxGeo() {
  const v = [], q = (a, b, c, d, n) => { for (const p of [a, b, c, a, c, d]) v.push(...p, ...n); };
  const F = [[[.5, -.5, .5], [.5, -.5, -.5], [.5, .5, -.5], [.5, .5, .5], [1, 0, 0]], [[-.5, -.5, -.5], [-.5, -.5, .5], [-.5, .5, .5], [-.5, .5, -.5], [-1, 0, 0]], [[-.5, .5, .5], [.5, .5, .5], [.5, .5, -.5], [-.5, .5, -.5], [0, 1, 0]],
    [[-.5, -.5, -.5], [.5, -.5, -.5], [.5, -.5, .5], [-.5, -.5, .5], [0, -1, 0]], [[-.5, -.5, .5], [.5, -.5, .5], [.5, .5, .5], [-.5, .5, .5], [0, 0, 1]], [[.5, -.5, -.5], [-.5, -.5, -.5], [-.5, .5, -.5], [.5, .5, -.5], [0, 0, -1]]];
  F.forEach(f => q(...f)); return v;
}
/* turned on a lathe round the x axis: profile = [[x, radius], ...] outward side left to right */
export function lathe(prof, n = 48) {
  const v = [];
  for (let i = 0; i < prof.length - 1; i++) {
    const [x0, r0] = prof[i], [x1, r1] = prof[i + 1], dx = x1 - x0, dr = r1 - r0, l = Math.hypot(dx, dr) || 1, nx = -dr / l, nr = dx / l;
    for (let k = 0; k < n; k++) {
      const a = k / n * 6.28318, b = (k + 1) / n * 6.28318, P = (x, r, t) => [x, r * Math.cos(t), r * Math.sin(t), nx, nr * Math.cos(t), nr * Math.sin(t)];
      v.push(...P(x0, r0, a), ...P(x1, r1, b), ...P(x1, r1, a), ...P(x0, r0, a), ...P(x0, r0, b), ...P(x1, r1, b));
    }
  }
  return v;
}

const VS = `#version 300 es
layout(location=0) in vec3 p; layout(location=1) in vec3 n; layout(location=2) in mat4 m; layout(location=6) in vec4 c; layout(location=7) in vec4 q;
uniform mat4 VP, LP; out vec3 W, N, O; out vec4 S, C, Q;
void main(){ vec4 w = m * vec4(p,1.); W = w.xyz; O = p; vec3 s = vec3(dot(m[0].xyz,m[0].xyz), dot(m[1].xyz,m[1].xyz), dot(m[2].xyz,m[2].xyz));
  N = mat3(m) * (n / max(s, vec3(1e-8))); S = LP * w; C = c; Q = q; gl_Position = VP * w; }`;
const FS = `#version 300 es
precision highp float; in vec3 W, N, O; in vec4 S, C, Q; out vec4 o;
uniform vec3 eye, sun, sunC, sky, gnd, bg; uniform vec2 fog; uniform highp sampler2DShadow sh; uniform sampler2D pic, floorPic; uniform float plan, sm;
float shade(vec3 n){ vec3 s = S.xyz / S.w * .5 + .5; if (s.z > 1. || any(lessThan(s.xy, vec2(0.))) || any(greaterThan(s.xy, vec2(1.)))) return 1.;
  float b = max(.0022 * (1. - dot(n, sun)), .0007), a = 0.; for (int i = -2; i <= 2; i++) for (int j = -2; j <= 2; j++) a += texture(sh, vec3(s.xy + vec2(i, j) * sm, s.z - b)); return a / 25.; }
vec3 room(vec3 r, float g){ float y = r.y; vec3 c = mix(gnd, sky, smoothstep(-.35, .55, y)); float w = mix(.05, .5, g);
  c += sky * 2.6 * smoothstep(.62 - w, .62 + w, y) * smoothstep(-.7 - w, -.1 + w, r.z); c += sunC * .55 * smoothstep(.1 + w, .0, abs(y - .22)) * smoothstep(.1, .8, -r.z); return c; }
void main(){ vec3 n = normalize(N), v = normalize(eye - W), h = normalize(v + sun); if (dot(n, v) < 0.) n = -n; vec3 c = C.rgb; float ro = Q.x, k = Q.y;
  if (Q.z > 1.5) { vec3 b = pow(bg, vec3(2.2)) * mix(.5, 1., shade(n)); b = mix(b, vec3(1.), texture(floorPic, W.xz / plan + .5).a * .9 * (1. - smoothstep(fog.x, fog.y, length(W.xz)))); o = vec4(pow(b, vec3(1. / 2.2)), 1.); return; }
  else if (Q.z > .5) { float f = step(.7, abs(normalize(N).x)); vec2 u = vec2(O.z * sign(N.x), O.y) * .5 + .5; c = mix(c, vec3(.88), texture(pic, vec2(1. - u.x, 1. - u.y)).a * f); }
  float nl = max(dot(n, sun), 0.), nv = max(dot(n, v), .001), nh = max(dot(n, h), 0.), vh = max(dot(v, h), 0.), a = ro * ro, d = nh * nh * (a * a - 1.) + 1.;
  float D = a * a / (3.1416 * d * d), g = .5 / mix(2. * nl * nv, nl + nv, a); vec3 F0 = mix(vec3(.04), c, k), F = F0 + (1. - F0) * pow(1. - vh, 5.);
  float s = nl > 0. ? shade(n) : 0.; vec3 dif = c * (1. - k);
  vec3 l = (dif / 3.1416 + min(D * g, 12.) * F) * sunC * nl * s;
  l += dif * mix(gnd, sky, n.y * .5 + .5) * .9; vec3 r = reflect(-v, n); l += room(r, ro) * (F0 + (max(vec3(1. - ro), F0) - F0) * pow(1. - nv, 5.)) * mix(.9, .35, ro * (1. - k));
  l += c * Q.w; l = l * (2.51 * l + .03) / (l * (2.43 * l + .59) + .14); l = pow(clamp(l, 0., 1.), vec3(1. / 2.2));
  o = vec4(mix(l, bg, smoothstep(fog.x, fog.y, length(W.xz)) * step(Q.w, 5.)), 1.); }`;

export function make(canvas) {
  const gl = canvas.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance' }); if (!gl) return null;
  const prog = (a, b) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, a], [gl.FRAGMENT_SHADER, b]]) { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o);
    if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); gl.attachShader(p, o); } gl.linkProgram(p); const u = {}; return { p, u: n => u[n] || (u[n] = gl.getUniformLocation(p, n)) }; };
  const main = prog(VS, FS), dep = prog(VS, '#version 300 es\nprecision highp float; out vec4 o; void main(){ o = vec4(1.); }');
  const Z = 1536, dt = gl.createTexture(), fb = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, dt);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, Z, Z, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, dt, 0); gl.drawBuffers([gl.NONE]); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  const tex = (unit, src) => { const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t);
    if (src) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src); gl.generateMipmap(gl.TEXTURE_2D); const x = gl.getExtension('EXT_texture_filter_anisotropic'); if (x) gl.texParameterf(gl.TEXTURE_2D, x.TEXTURE_MAX_ANISOTROPY_EXT, 8); }
    else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); return t; };
  tex(1); tex(2);
  const meshes = [];
  const api = {
    lost: false, face: c => tex(1, c), ground: c => tex(2, c),
    mesh(v) { const a = gl.createVertexArray(), b = gl.createBuffer(), i = gl.createBuffer(); gl.bindVertexArray(a); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW);
      for (const k of [0, 1]) { gl.enableVertexAttribArray(k); gl.vertexAttribPointer(k, 3, gl.FLOAT, false, 24, k * 12); }
      gl.bindBuffer(gl.ARRAY_BUFFER, i); for (let k = 0; k < 6; k++) { gl.enableVertexAttribArray(2 + k); gl.vertexAttribPointer(2 + k, 4, gl.FLOAT, false, 96, k * 16); gl.vertexAttribDivisor(2 + k, 1); }
      const m = { a, i, n: v.length / 6, d: new Float32Array(96), c: 0 }; meshes.push(m); return m; },
    draw(o) {
      const w = canvas.width, h = canvas.height, sun = unit(o.sun), s = o.span || 5, at = o.focus || o.at;
      const PJ = persp(o.fov, w / h, .1, 80); PJ[8] = -(o.shift || 0); PJ[9] = -(o.lift || 0); const VP = mul(PJ, look(o.eye, o.at)), LP = mul(ortho(s, .1, s * 6), look(at.map((v, i) => v + sun[i] * s * 3), at));
      meshes.forEach(m => m.c = 0);
      for (const it of o.items) { const m = it.g; if ((m.c + 1) * 24 > m.d.length) { const d = new Float32Array(m.d.length * 2); d.set(m.d); m.d = d; } const k = m.c++ * 24; m.d.set(it.m, k); m.d.set(it.c, k + 16); m.d[k + 19] = 1; m.d[k + 20] = it.r ?? .7; m.d[k + 21] = it.k || 0; m.d[k + 22] = it.t || 0; m.d[k + 23] = it.e || 0; }
      for (const m of meshes) if (m.c) { gl.bindBuffer(gl.ARRAY_BUFFER, m.i); gl.bufferData(gl.ARRAY_BUFFER, m.d.subarray(0, m.c * 24), gl.DYNAMIC_DRAW); }
      const all = () => { for (const m of meshes) if (m.c) { gl.bindVertexArray(m.a); gl.drawArraysInstanced(gl.TRIANGLES, 0, m.n, m.c); } };
      gl.enable(gl.DEPTH_TEST); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, null);
      gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.viewport(0, 0, Z, Z); gl.clear(gl.DEPTH_BUFFER_BIT); gl.useProgram(dep.p); gl.uniformMatrix4fv(dep.u('VP'), false, LP); gl.uniformMatrix4fv(dep.u('LP'), false, LP);
      gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.6, 3); all(); gl.disable(gl.POLYGON_OFFSET_FILL);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, w, h); const bg = o.bg.map(v => Math.pow(v, 1 / 2.2)); gl.clearColor(...bg, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.bindTexture(gl.TEXTURE_2D, dt); gl.useProgram(main.p); const u = main.u;
      gl.uniformMatrix4fv(u('VP'), false, VP); gl.uniformMatrix4fv(u('LP'), false, LP); gl.uniform1i(u('sh'), 0); gl.uniform1i(u('pic'), 1); gl.uniform1i(u('floorPic'), 2);
      gl.uniform3fv(u('eye'), o.eye); gl.uniform3fv(u('sun'), sun); gl.uniform3fv(u('sunC'), o.sunC || [3.4, 3.2, 3]); gl.uniform3fv(u('sky'), o.sky || [.6, .68, .8]); gl.uniform3fv(u('gnd'), o.gnd || [.2, .2, .2]); gl.uniform3fv(u('bg'), bg);
      gl.uniform2fv(u('fog'), o.fog || [90, 99]); gl.uniform1f(u('plan'), o.plan || 10); gl.uniform1f(u('sm'), (o.soft || 1.4) / Z); all();
    }
  };
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); api.lost = true; canvas.dispatchEvent(new Event('gl:lost')); });
  return api;
}

/* draws only while something moves, the picture is on screen and the tab is open. step(dt) returns true to go on */
export function loop(host, canvas, step, maxDpr = 2) {
  let on = true, run = false, last = 0, w = 0, h = 0;
  const kick = () => { if (!run) { run = true; requestAnimationFrame(tick); } };
  const tick = t => { run = false; if (!on || document.hidden || !w) { last = 0; return; } const dt = Math.min(.05, last ? (t - last) / 1000 : .016); last = t; if (step(dt)) kick(); else last = 0; };
  const size = () => { if (w === host.clientWidth && h === host.clientHeight) return; w = host.clientWidth; h = host.clientHeight; const k = Math.min(devicePixelRatio || 1, maxDpr); canvas.width = Math.max(1, Math.round(w * k)); canvas.height = Math.max(1, Math.round(h * k)); kick(); };
  new ResizeObserver(size).observe(host); size();
  new IntersectionObserver(e => { on = e[e.length - 1].isIntersecting; if (on) kick(); }).observe(host);
  document.addEventListener('visibilitychange', kick); return kick;
}
