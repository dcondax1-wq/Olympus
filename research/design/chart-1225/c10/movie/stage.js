/* The set and the camera: raw WebGL2. A room made of three surfaces that belong to one chart:
   the back wall = price over time, the floor = contracts (and bought against sold) under each bar, the side wall = volume by price.
   World units are CSS pixels of the flat chart, so with fold = 0 and no angles the picture IS the exact chart. Knows nothing about markets. */
(function (root) {
  'use strict';
  const N = 16;                                                    // floats per rectangle
  const VS = `#version 300 es
precision highp float;
layout(location=0) in vec2 q; layout(location=1) in vec4 a0; layout(location=2) in vec4 a1; layout(location=3) in vec4 a2; layout(location=4) in vec4 a3;
uniform mat4 M; uniform vec4 box; uniform vec4 lens; uniform vec4 now; uniform float dpr;
out vec2 p; flat out vec2 h; flat out vec4 col; flat out vec4 k; flat out float c; out vec3 w; out float u;
vec3 fold(vec2 s, float pl, float z){ float a = lens.x * 1.5708;
  if (pl < .5) return vec3(s, z); if (pl < 1.5) return vec3(s.x, box.w + 24. + s.y*cos(a), s.y*sin(a)*1.8); return vec3(box.x + s.x*cos(a), s.y, s.x*sin(a)); }
void main(){
  float pl = a1.x, ca = cos(a1.y), sa = sin(a1.y); vec4 mid = M * vec4(fold(a0.xy, pl, a1.z), 1.);
  float coc = min(abs(mid.w - lens.y) * lens.z, 2.6) * (a0.z > 40. && pl < .5 ? .12 : 1.); c = (.5/dpr + coc) * max(mid.w,.2) / lens.w;
  vec2 e = a0.zw + c + .6; vec2 d = q * e; p = d; h = a0.zw; vec2 r = a0.xy + vec2(d.x*ca - d.y*sa, d.x*sa + d.y*ca);
  w = vec3(r, pl); u = q.x*.5+.5; col = a2; k = vec4(a1.w, a3.xyz);
  gl_Position = M * vec4(fold(r, pl, a1.z), 1.); }`;
  const FS = `#version 300 es
precision highp float;
in vec2 p; flat in vec2 h; flat in vec4 col; flat in vec4 k; flat in float c; in vec3 w; in float u; out vec4 o;
uniform vec4 box; uniform vec4 now; uniform vec4 clip; uniform float dpr;
float cov(float x, float hw, float c){ return clamp((min(x+c,hw)-max(x-c,-hw))/(2.*c),0.,1.); }
float bx(vec2 q, vec2 b){ return cov(q.x,b.x,c)*cov(q.y,b.y,c); }
void main(){
  float st = k.x, a = 0.; vec3 C = col.rgb;
  float dx = (w.x - now.x), lit = mix(1., now.z + (1.-now.z)*exp(-abs(dx)/now.w), k.y);
  if (st < .5) { a = bx(p, h); C *= mix(1., mix(.62, 1.04, smoothstep(0.,1.,u)), k.y); }                    // solid, lit from the present
  else if (st < 1.5) { vec2 i = max(h - min(vec2(1.15), h*.5), vec2(0.)); float O = bx(p,h), I = bx(p,i); a = (O - I) + I*.2; C *= mix(1., mix(.7,1.15,u), k.y); }   // hollow
  else if (st < 2.5) { vec2 v = p/h*.5+.5; float t = k.w > 0. ? 1.-v.y : v.y; a = bx(p,h) * smoothstep(0.,.02, v.x - t) * mix(.25,1.,v.x) * mix(.55,1.,t); }                 // a beam that opens to the right
  else if (st < 3.5) { vec2 v = p/h; float d = dot(v,v); a = exp(-d*4.5)*smoothstep(1.,.6,d); }              // a pool of light
  else if (st < 4.5) { a = bx(p,h) * smoothstep(.0,.12, abs(fract(p.x/k.w)-.5)*2.-.42); }                    // dashes
  else { a = bx(p,h) * mix(1., 0., clamp(u*k.w + (1.-u)*(1.-k.w),0.,1.)); }                                    // fades to one side
  a *= col.a * lit;
  if (w.z < 1.5) a *= smoothstep(box.x - 2., box.x + 10., w.x);
  if (w.z < .5) a *= smoothstep(box.y - 6., box.y + 10., w.y) * smoothstep(box.w + .5, box.w - .5, w.y);
  else if (w.z > 1.5) a *= smoothstep(box.y - 6., box.y + 10., w.y) * smoothstep(box.w + .5, box.w - .5, w.y);
  vec2 s = gl_FragCoord.xy/dpr; a *= smoothstep(clip.x + 1., clip.x - 10., s.x) * smoothstep(clip.y, clip.y + 26., s.y) * smoothstep(clip.z, clip.z - 14., s.y);
  o = vec4(C*a, a*(1.-k.z)); }`;
  const QV = `#version 300 es
in vec2 q; out vec2 v; void main(){ v = q*.5+.5; gl_Position = vec4(q,0.,1.); }`;
  const BLUR = `#version 300 es
precision highp float; in vec2 v; out vec4 o; uniform sampler2D t; uniform vec2 d; uniform float thr;
void main(){ vec3 s = texture(t,v).rgb*.2270; s += (texture(t,v+d*1.3846).rgb+texture(t,v-d*1.3846).rgb)*.3162; s += (texture(t,v+d*3.2308).rgb+texture(t,v-d*3.2308).rgb)*.0703;
  if (thr > 0.) { float l = max(s.r,max(s.g,s.b)); s *= smoothstep(thr, thr+.45, l); } o = vec4(s,1.); }`;
  const RAYS = `#version 300 es
precision highp float; in vec2 v; out vec4 o; uniform sampler2D t; uniform vec2 at; uniform float len, dec;
void main(){ vec2 s = (at - v) * len / 14.; vec2 p = v; vec3 c = vec3(0.); float w = 1., n = 0.; for (int i=0;i<14;i++){ c += texture(t,p).rgb*w; n += w; w *= dec; p += s; } o = vec4(c/n,1.); }`;
  const COMP = `#version 300 es
precision highp float; in vec2 v; out vec4 o; uniform sampler2D s, b, r, prev; uniform vec4 m; uniform vec2 res; uniform float seed;
float hash(vec2 p){ vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
void main(){ vec3 c = texture(s,v).rgb + texture(b,v).rgb*m.x + texture(r,v).rgb*vec3(.72,.9,1.12)*m.y;
  c = c / (1. + max(max(c.r,c.g),c.b)*.16) * 1.1; float g = hash(gl_FragCoord.xy + seed) - .5; c += g * m.z * (.35 + .65*sqrt(max(max(c.r,c.g),c.b)));
  if (m.w < 1.) c = mix(texture(prev,v).rgb, c, m.w); o = vec4(max(c,0.),1.); }`;

  function Stage(canvas) {
    const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: false }); if (!gl) return null;
    const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(x)); return x; };
    const prog = (v, f) => { const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, v)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, f)); gl.bindAttribLocation(p, 0, 'q'); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); const u = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); } return { p, u }; };
    const S = { gl, n: 0, buf: new Float32Array(N * 4096), W: 1, H: 1, dpr: 1, quality: 1 };
    let A, B, R, K, vao, quad, inst, cap = 0, fb = {}, tick = 0;
    function init() {
      A = prog(VS, FS); B = prog(QV, BLUR); R = prog(QV, RAYS); K = prog(QV, COMP); cap = 0; fb = {};
      quad = gl.createBuffer(); inst = gl.createBuffer(); vao = gl.createVertexArray(); gl.bindVertexArray(vao);
      gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, inst); for (let i = 0; i < 4; i++) { gl.enableVertexAttribArray(i + 1); gl.vertexAttribPointer(i + 1, 4, gl.FLOAT, false, N * 4, i * 16); gl.vertexAttribDivisor(i + 1, 1); }
    }
    const tex = (w, h) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, a, b); const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, f, w, h }; };
    S.resize = (w, h, dpr) => { S.W = w; S.H = h; S.dpr = dpr; const a = Math.round(w * dpr), b = Math.round(h * dpr); if (canvas.width === a && canvas.height === b && fb.s) return; canvas.width = a; canvas.height = b;
      for (const k in fb) { gl.deleteTexture(fb[k].t); gl.deleteFramebuffer(fb[k].f); } const q = [Math.ceil(a / 4), Math.ceil(b / 4)]; fb = { s: tex(a, b), prev: tex(a, b), b1: tex(q[0], q[1]), b2: tex(q[0], q[1]), r1: tex(q[0], q[1]), r2: tex(q[0], q[1]) }; };
    S.clear = () => { S.n = 0; };
    /** one rectangle. pl 0 wall, 1 floor, 2 side wall. style 0 solid 1 hollow 2 beam 3 pool 4 dashes 5 fade */
    S.rect = (cx, cy, hx, hy, c, al, o) => {
      if (S.n * N + N > S.buf.length) { const b = new Float32Array(S.buf.length * 2); b.set(S.buf); S.buf = b; }
      const b = S.buf, i = S.n++ * N; o = o || {}; b[i] = cx; b[i + 1] = cy; b[i + 2] = hx; b[i + 3] = hy; b[i + 4] = o.pl || 0; b[i + 5] = o.ang || 0; b[i + 6] = o.z || 0; b[i + 7] = o.st || 0; b[i + 8] = c[0]; b[i + 9] = c[1]; b[i + 10] = c[2]; b[i + 11] = al; b[i + 12] = o.lit == null ? 1 : o.lit; b[i + 13] = o.add || 0; b[i + 14] = o.v || 0; b[i + 15] = 0; };
    S.line = (x0, y0, x1, y1, w, c, al, o) => { const dx = x1 - x0, dy = y1 - y0, l = Math.hypot(dx, dy); o = Object.assign({}, o); o.ang = Math.atan2(dy, dx); S.rect((x0 + x1) / 2, (y0 + y1) / 2, l / 2 + w * 0.3, w / 2, c, al, o); };
    const full = (p, dst) => { gl.useProgram(p.p); gl.bindFramebuffer(gl.FRAMEBUFFER, dst ? dst.f : null); gl.viewport(0, 0, dst ? dst.w : canvas.width, dst ? dst.h : canvas.height); };
    const bind = (u, i, t) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t.t); gl.uniform1i(u, i); };
    /** keep the picture that is on screen: the next cut dissolves out of it */
    S.hold = () => { S.want = true; };
    S.draw = (v) => {
      if (gl.isContextLost()) return; if (S.want && S.drawn) { S.want = false; S.compose(v.last || v, fb.prev, 1); }
      gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, inst); const need = S.n * N * 4; if (need > cap) { cap = need * 2; gl.bufferData(gl.ARRAY_BUFFER, cap, gl.DYNAMIC_DRAW); } gl.bufferSubData(gl.ARRAY_BUFFER, 0, S.buf, 0, S.n * N);
      gl.bindFramebuffer(gl.FRAMEBUFFER, fb.s.f); gl.viewport(0, 0, canvas.width, canvas.height); gl.clearColor(0.008, 0.010, 0.018, 1); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.useProgram(A.p); const u = A.u;
      gl.uniformMatrix4fv(u.M, false, v.M); gl.uniform4fv(u.box, v.box); gl.uniform4fv(u.lens, v.lens); gl.uniform4fv(u.now, v.now); gl.uniform4f(u.clip, v.clip[0], S.H - v.clip[1], S.H - v.clip[2], 0); gl.uniform1f(u.dpr, S.dpr);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, S.n); gl.disable(gl.BLEND);
      full(B, fb.b1); bind(B.u.t, 0, fb.s); gl.uniform2f(B.u.d, 1 / fb.b1.w, 0); gl.uniform1f(B.u.thr, 0.22); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      full(B, fb.b2); bind(B.u.t, 0, fb.b1); gl.uniform2f(B.u.d, 0, 1 / fb.b1.h); gl.uniform1f(B.u.thr, 0); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      if (v.rays > 0.01) { const at = v.at; full(R, fb.r1); bind(R.u.t, 0, fb.b2); gl.uniform2f(R.u.at, at[0], at[1]); gl.uniform1f(R.u.len, 0.62); gl.uniform1f(R.u.dec, 0.93); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        full(R, fb.r2); bind(R.u.t, 0, fb.r1); gl.uniform2f(R.u.at, at[0], at[1]); gl.uniform1f(R.u.len, 0.05); gl.uniform1f(R.u.dec, 1); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
      full(B, fb.b1); bind(B.u.t, 0, fb.b2); gl.uniform2f(B.u.d, 2.2 / fb.b1.w, 0); gl.uniform1f(B.u.thr, 0); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      full(B, fb.b2); bind(B.u.t, 0, fb.b1); gl.uniform2f(B.u.d, 0, 2.2 / fb.b1.h); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      S.compose(v, null, v.mix == null ? 1 : v.mix); S.drawn = true;
    };
    S.compose = (v, dst, mix) => { full(K, dst); bind(K.u.s, 0, fb.s); bind(K.u.b, 1, fb.b2); bind(K.u.r, 2, fb.r2); if (dst !== fb.prev) bind(K.u.prev, 3, fb.prev); else bind(K.u.prev, 3, fb.b1); gl.uniform4f(K.u.m, v.bloom, v.rays, v.grain, mix); gl.uniform1f(K.u.seed, v.grain ? (tick = (tick + 1) % 64) * 7.3 : 0); gl.bindVertexArray(vao); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); };
    canvas.addEventListener('webglcontextlost', (e) => e.preventDefault()); canvas.addEventListener('webglcontextrestored', () => { init(); canvas.width = 0; S.resize(S.W, S.H, S.dpr); S.onback && S.onback(); });
    init(); return S;
  }

  /** the camera: turns the angles into one matrix that keeps the right edge of the wall (the price axis) and its left edge in frame */
  function camera(o) {
    const s = o.s, rad = Math.PI / 180, ya = o.yaw * rad * s, pi = o.pitch * rad * s, ro = o.roll * rad * s, D = o.D, b = o.box, cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2;
    const cyw = Math.cos(ya), syw = Math.sin(ya), cp = Math.cos(pi), sp = Math.sin(pi), cr = Math.cos(ro), sr = Math.sin(ro);
    const rot = (x, y, z) => { x -= cx; y -= cy; const x1 = x * cyw + z * -syw, z1 = x * syw + z * cyw, y2 = y * cp + z1 * sp, z2 = -y * sp + z1 * cp; return [x1 * cr - y2 * sr, x1 * sr + y2 * cr, z2]; };
    const flat = (x, y, z) => { const r = rot(x, y, z), w = 1 - r[2] / D; return [r[0] / w, r[1] / w, w]; };
    const a = flat(b[2], cy, 0), l = flat(b[0], cy, 0), L = b[0] + o.inset * s, k = (b[2] - L) / (a[0] - l[0]), ox = b[2] - k * a[0], oy = b[1] - Math.min(k * flat(b[0], b[1], 0)[1], k * flat(b[2], b[1], 0)[1]);
    // clip = [ (k*x' + ox*w)*2/W - w , ...]
    const col = (x, y, z, one) => { const x1 = x * cyw + z * -syw, z1 = x * syw + z * cyw, y2 = y * cp + z1 * sp, z2 = -y * sp + z1 * cp; const X = x1 * cr - y2 * sr, Y = x1 * sr + y2 * cr, w = (one ? 1 : 0) - z2 / D; return [(k * X + ox * w) * 2 / o.W - w, w - (k * Y + oy * w) * 2 / o.H, 0, w]; };
    const c0 = col(1, 0, 0), c1 = col(0, 1, 0), c2 = col(0, 0, 1), t = col(-cx, -cy, 0, 1), M = new Float32Array([...c0, ...c1, ...c2, ...t]);
    const P = (x, y, z) => { const r = flat(x, y, z || 0); return [k * r[0] + ox, k * r[1] + oy, r[2]]; }, f = s * Math.PI / 2;
    return { M, k, P, wall: (x, y) => P(x, y, 0), floor: (x, y) => P(x, b[3] + 24 + y * Math.cos(f), y * Math.sin(f) * 1.8), side: (x, y) => P(b[0] + x * Math.cos(f), y, x * Math.sin(f)) };
  }
  root.FilmStage = { Stage, camera };
})(window);
