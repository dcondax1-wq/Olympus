/* Small WebGL2 layer: matrices, programs, HDR targets, bloom. No library. */
const M4 = {
  persp(fy, a, n, f) { const t = 1 / Math.tan(fy / 2), k = 1 / (n - f); return new Float32Array([t / a, 0, 0, 0, 0, t, 0, 0, 0, 0, (f + n) * k, -1, 0, 0, 2 * f * n * k, 0]); },
  look(e, c) { let z = V3.norm(V3.sub(e, c)), x = V3.norm(V3.cross([0, 1, 0], z)), y = V3.cross(z, x); return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -V3.dot(x, e), -V3.dot(y, e), -V3.dot(z, e), 1]); },
  mul(a, b) { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; },
  pt(m, p) { const w = m[3] * p[0] + m[7] * p[1] + m[11] * p[2] + m[15]; return [(m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12]) / w, (m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13]) / w, w]; },
};
const V3 = {
  sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul: (a, k) => [a[0] * k, a[1] * k, a[2] * k], dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], len: (a) => Math.hypot(a[0], a[1], a[2]), norm: (a) => V3.mul(a, 1 / (Math.hypot(a[0], a[1], a[2]) || 1)), mix: (a, b, t) => a.map((v, i) => v + (b[i] - v) * t),
};
const HEAD = `#version 300 es
precision highp float; precision highp int;
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
`;
function makeGL(canvas) {
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' }); if (!gl) return null;
  const f32 = gl.getExtension('EXT_color_buffer_float'), f16 = f32 || gl.getExtension('EXT_color_buffer_half_float'); gl.getExtension('OES_texture_float_linear');
  const FMT = f32 ? gl.R11F_G11F_B10F : f16 ? gl.RGBA16F : gl.RGBA8, hdr = !!f16;
  function prog(vs, fs, attrs) {
    const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const o = gl.createShader(t); gl.shaderSource(o, HEAD + s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o) + '\n' + s.slice(0, 200)); gl.attachShader(p, o); }
    (attrs || []).forEach((a, i) => gl.bindAttribLocation(p, i, a)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i), k = a.name.replace('[0]', ''); u[k] = [gl.getUniformLocation(p, a.name), a.type, a.size]; }
    return { p, set(o) { for (const k in o) { const q = u[k]; if (!q) continue; const [l, t, sz] = q, v = o[k]; if (t === gl.FLOAT) sz > 1 ? gl.uniform1fv(l, v) : gl.uniform1f(l, v); else if (t === gl.FLOAT_VEC2) gl.uniform2fv(l, v); else if (t === gl.FLOAT_VEC3) gl.uniform3fv(l, v); else if (t === gl.FLOAT_VEC4) gl.uniform4fv(l, v); else if (t === gl.FLOAT_MAT4) gl.uniformMatrix4fv(l, false, v); else gl.uniform1i(l, v); } return this; }, use(o) { gl.useProgram(p); return o ? this.set(o) : this; } };
  }
  function vao(list, idx) {   // list: [data, size, type, normalized, divisor?, stride?, offset?]
    const v = gl.createVertexArray(); gl.bindVertexArray(v); list.forEach((a, i) => { if (!a) return; let b = a.buf; if (!b) { b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, a.d, gl.STATIC_DRAW); } else gl.bindBuffer(gl.ARRAY_BUFFER, b); a.buf = b; gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, a.s, a.t || gl.FLOAT, !!a.n, a.st || 0, a.o || 0); if (a.div) gl.vertexAttribDivisor(i, a.div); });
    if (idx) { const b = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, b); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW); } gl.bindVertexArray(null); return v;
  }
  const empty = gl.createVertexArray(); const tri = () => { gl.bindVertexArray(empty); gl.drawArrays(gl.TRIANGLES, 0, 3); };
  const FS = `out vec2 uv;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);uv=p;gl_Position=vec4(p*2.-1.,0,1);}`;
  function tex(w, h, f) { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, f || FMT, w, h); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, fb, w, h }; }
  const down = prog(FS, `in vec2 uv;uniform sampler2D s;uniform vec2 px;uniform float first;out vec4 o;
    vec3 g(vec2 d){vec3 c=texture(s,uv+d*px).rgb;return first>.5?c/(1.+max(c.r,max(c.g,c.b))*.25):c;}
    void main(){vec3 c=g(vec2(0))*.25+(g(vec2(-1,-1))+g(vec2(1,-1))+g(vec2(-1,1))+g(vec2(1,1)))*.125+(g(vec2(-2,0))+g(vec2(2,0))+g(vec2(0,-2))+g(vec2(0,2)))*.0625;o=vec4(min(c,vec3(24)),1);}`);
  const up = prog(FS, `in vec2 uv;uniform sampler2D s;uniform vec2 px;uniform float k;out vec4 o;
    void main(){vec3 c=texture(s,uv).rgb*.25;c+=(texture(s,uv+px*vec2(-1,0)).rgb+texture(s,uv+px*vec2(1,0)).rgb+texture(s,uv+px*vec2(0,-1)).rgb+texture(s,uv+px*vec2(0,1)).rgb)*.125;c+=(texture(s,uv+px*vec2(-1,-1)).rgb+texture(s,uv+px*vec2(1,-1)).rgb+texture(s,uv+px*vec2(-1,1)).rgb+texture(s,uv+px).rgb)*.0625;o=vec4(c*k,1);}`);
  const comp = prog(FS, `in vec2 uv;uniform sampler2D s,b;uniform vec2 res;uniform float seed,bloom,expo,foot,fade;out vec4 o;
    vec3 tone(vec3 x){x*=expo;return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
    void main(){vec3 c=texture(s,uv).rgb+texture(b,uv).rgb*bloom;vec2 q=uv-.5;c*=1.-dot(q*vec2(.9,.75),q)*.85;c*=mix(1.,smoothstep(-.02,.30,uv.y),foot);c*=fade;c=pow(tone(max(c,0.)),vec3(1./2.2));
    float n=h21(gl_FragCoord.xy+seed*91.7)+h21(gl_FragCoord.yx*1.31+seed*37.1)-1.;o=vec4(c+n/255.*1.2,1);}`);
  let T = null;
  function size(w, h) {
    if (T) { gl.deleteFramebuffer(T.ms); T.rb.forEach((r) => gl.deleteRenderbuffer(r)); [T.res, ...T.mips, ...T.ups].forEach((x) => { gl.deleteTexture(x.t); gl.deleteFramebuffer(x.fb); }); }
    const smp = Math.min(4, (gl.getInternalformatParameter(gl.RENDERBUFFER, FMT, gl.SAMPLES) || [0])[0] || 0), ms = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, ms);
    const rb = [[FMT, gl.COLOR_ATTACHMENT0], [gl.DEPTH_COMPONENT24, gl.DEPTH_ATTACHMENT]].map(([f, a]) => { const r = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r); smp ? gl.renderbufferStorageMultisample(gl.RENDERBUFFER, smp, f, w, h) : gl.renderbufferStorage(gl.RENDERBUFFER, f, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, a, gl.RENDERBUFFER, r); return r; });
    const mips = [], ups = []; let a = w, c = h; for (let i = 0; i < 6; i++) { a = Math.max(2, a >> 1); c = Math.max(2, c >> 1); mips.push(tex(a, c)); ups.push(tex(a, c)); } T = { w, h, ms, rb, res: tex(w, h), mips, ups, smp };
  }
  const bind = (t, u) => { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, t); };
  function begin() { gl.bindFramebuffer(gl.FRAMEBUFFER, T.ms); gl.viewport(0, 0, T.w, T.h); gl.depthMask(true); gl.depthRange(0, 1); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); }
  function end(o) {
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, T.ms); gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [gl.DEPTH_ATTACHMENT]); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, T.res.fb); gl.blitFramebuffer(0, 0, T.w, T.h, 0, 0, T.w, T.h, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.bindFramebuffer(gl.READ_FRAMEBUFFER, T.ms); gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [gl.COLOR_ATTACHMENT0]);
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE); let src = T.res; down.use({ s: 0 }); T.mips.forEach((m, i) => { gl.bindFramebuffer(gl.FRAMEBUFFER, m.fb); gl.viewport(0, 0, m.w, m.h); bind(src.t, 0); down.set({ px: [1 / src.w, 1 / src.h], first: i ? 0 : 1 }); tri(); src = m; });
    // up: each level keeps its own light and adds the wider one beneath it
    const W = [.8, .8, .7, .55, .40, .30]; for (let i = 5; i >= 0; i--) { const d = T.ups[i]; gl.bindFramebuffer(gl.FRAMEBUFFER, d.fb); gl.viewport(0, 0, d.w, d.h); gl.disable(gl.BLEND); up.use({ s: 0, px: [1 / d.w, 1 / d.h], k: W[i] }); bind(T.mips[i].t, 0); tri(); if (i < 5) { const l = T.ups[i + 1]; gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); up.set({ px: [1 / l.w, 1 / l.h], k: 1 }); bind(l.t, 0); tri(); } }
    gl.disable(gl.BLEND); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height); comp.use(Object.assign({ s: 0, b: 1, res: [canvas.width, canvas.height] }, o)); bind(T.res.t, 0); bind(T.ups[0].t, 1); tri();
  }
  return { gl, prog, vao, tri, size, begin, end, FS, bind, hdr, info: () => ({ w: T.w, h: T.h, samples: T.smp, hdr, fmt: f32 ? 'R11G11B10F' : f16 ? 'RGBA16F' : 'RGBA8' }) };
}
