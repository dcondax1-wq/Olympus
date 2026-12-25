/* The front line, part 2: the ground (raw WebGL2). Under the price: contracts BOUGHT at each price so far that day. Over the price: contracts SOLD.
   Drawn like the height lines of a map: each line is a fixed number of contracts (said on the page). A bar only ever adds to its own right: no look-ahead. */
(function (root) {
  'use strict';
  const VS = `#version 300 es
  in vec2 p; void main(){ gl_Position = vec4(p, 0., 1.); }`;
  const FS = `#version 300 es
  precision highp float; precision highp sampler2D;
  uniform sampler2D F, E; uniform vec2 res; uniform vec4 T, P, box; uniform vec2 dim; uniform float dpr, step1, peak, now, dim1, time, sw; uniform vec4 hit;
  out vec4 o;
  float line(float v, float w){ float f = fwidth(v), d = abs(fract(v - .5) - .5) / max(f, 1e-5); return (1. - smoothstep(w - .5, w + .5, d)) * (1. - smoothstep(.28, .62, f)); }
  float h(vec2 q){ return fract(sin(dot(q, vec2(12.9898, 78.233))) * 43758.5453); }
  void main(){
    vec2 q = vec2(gl_FragCoord.x, res.y - gl_FragCoord.y) / dpr;                       // CSS pixels
    float idx = T.x + (q.x - T.y) * T.z, pr = P.x - (q.y - P.y) * P.z;                  // slot and price under this pixel
    vec2 uv = vec2((min(idx, T.w) - .5) / dim.x, (pr - P.w) / 2. / dim.y);
    vec2 v = texture(F, uv).rg;
    float si = clamp(floor(min(idx, now - 1e-3)), 0., dim.x - 1.); vec4 e = texelFetch(E, ivec2(int(si), 0), 0);
    float below = step(pr, (e.x + e.y) * .5), d = below > .5 ? (e.x - pr) / P.z : (pr - e.y) / P.z;     // px away from the front
    float x = below > .5 ? v.r : v.g, known = e.z;
    vec3 c1 = below > .5 ? vec3(.47, .82, 1.) : vec3(.67, .50, 1.), c0 = below > .5 ? vec3(.02, .13, .24) : vec3(.10, .045, .26);
    float in1 = smoothstep(1.5, 3., d) , n = clamp(x / peak, 0., 1.);
    float has = smoothstep(.45, .8, x / step1), L = line(x / step1, .5) * has, L5 = line(x / step1 / 5., .75) * smoothstep(3.5, 4.5, x / step1);
    float near = exp(-max(d, 0.) / 34.), edge = exp(-max(d - 2., 0.) / 3.2);
    vec3 c = c0 * (.30 + 1.15 * pow(n, .75)) + c1 * (.03 * n + .10 * near);
    c += c1 * (L * (.17 + .26 * n) + L5 * (.22 + .30 * n)) * smoothstep(3., 12., d);
    c += c1 * edge * .55;
        vec3 g = vec3(.30, .36, .46) * (.10 + .30 * near + .55 * edge);                       // bought / sold not recorded: bare grey ground
    c = mix(g, c, known);
    c *= in1 * mix(.45, 1., smoothstep(box.x - 10., box.x + 60., q.x));
    float dn = (now - idx) / T.z; c *= smoothstep(-1., 1.5, dn) * step(q.x, box.z);
    if (hit.w > 0.) { vec2 z = q - hit.xy; float k = hit.z, f = (1. - k) * (1. - k), run = exp(-pow((abs(z.x) - k * 330.) / 46., 2.)) * exp(-pow(z.y / 5., 2.)), burst = exp(-dot(z, z) / (300. + 2600. * k)); c += (hit.w > 1.5 ? vec3(.7, .9, 1.) : vec3(.82, .72, 1.)) * (run * .9 + burst * .7) * f * step(q.x, box.z); }
    c *= dim1 * smoothstep(box.y - 1., box.y + 26., q.y) * (1. - smoothstep(box.w - 26., box.w, q.y));
    c += (h(gl_FragCoord.xy) - .5) / 255.;
    o = vec4(c, 1.);
  }`;
  class Ground {
    constructor(cv) {
      const gl = this.gl = cv.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' }); this.cv = cv; if (!gl) return;
      const sh = (k, s) => { const x = gl.createShader(k); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(x)); return x; };
      const p = this.p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(p); gl.useProgram(p);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); const a = gl.getAttribLocation(p, 'p'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
      this.u = (n) => this._u[n] || (this._u[n] = gl.getUniformLocation(p, n)); this._u = {}; this.F = gl.createTexture(); this.E = gl.createTexture(); gl.uniform1i(this.u('F'), 0); gl.uniform1i(this.u('E'), 1);
      const tex = (i, t, f) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, f], [gl.TEXTURE_MAG_FILTER, f], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); }; tex(0, this.F, gl.LINEAR); tex(1, this.E, gl.NEAREST);
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    }
    /** running totals by price, smoothed over a few points for calm lines (the numbers on the page are never smoothed) */
    load(day) {
      this.day = day; const N = day.slots, R = day.rows, B = new Float32Array(R), S = new Float32Array(R), out = new Float32Array(N * R * 2), K = [], sg = 3.2; let ks = 0; for (let i = -9; i <= 9; i++) { K.push(Math.exp(-i * i / 2 / sg / sg)); ks += K[K.length - 1]; }
      const sm = (A, x, c) => { for (let r = 0; r < R; r++) { let v = 0; for (let i = -9; i <= 9; i++) { const q = r + i; if (q >= 0 && q < R) v += A[q] * K[i + 9]; } out[(r * N + x) * 2 + c] = v / ks; } };
      this.peak = 1; for (let x = 0; x < N; x++) { const b = day.bars[day.slot[x]]; if (b && b.f) { const q = (b.k0 - day.k0) / 2; for (let j = 0; j < b.f.length; j += 2) { B[q + j / 2] += b.f[j]; S[q + j / 2] += b.f[j + 1]; } } sm(B, x, 0); sm(S, x, 1); }
      const v = Array.from(out).filter((z) => z > 1).sort((a, b) => a - b); this.peak = v[Math.floor(v.length * .985)] || 1;
      const gl = this.gl; if (!gl) return; gl.activeTexture(gl.TEXTURE0); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG16F, N, R, 0, gl.RG, gl.FLOAT, out); this.eK = null;
    }
    /** s: {W,H,dpr, slotAt0..., } edges: Float32 per slot [low, high, recorded, 0] */
    draw(s) {
      const gl = this.gl, D = this.day; if (!gl || !D) return; const w = Math.round(s.W * s.dpr), h = Math.round(s.H * s.dpr); if (this.cv.width !== w || this.cv.height !== h) { this.cv.width = w; this.cv.height = h; } gl.viewport(0, 0, w, h);
      gl.activeTexture(gl.TEXTURE1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, D.slots, 1, 0, gl.RGBA, gl.FLOAT, s.edges);
      const f = (n, ...v) => gl['uniform' + v.length + 'f'](this.u(n), ...v); f('res', w, h); f('dpr', s.dpr); f('T', s.slot0, s.x0, 1 / s.slotPx, s.closed); f('P', s.pTop, s.yTop, s.perPx, D.k0); f('box', 0, s.top, s.right, s.bot); f('dim', D.slots, D.rows);
      f('step1', s.step); f('peak', this.peak); f('now', s.now); f('dim1', s.dim); f('hit', ...(s.hit || [0, 0, 0, 0])); gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
  }
  root.FrontGround = Ground;
})(window);
