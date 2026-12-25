/* THE 3D ENGINE OF THE HOME SCREENS (owner 2026-12-25: hearts 3, 11, 12 and 18 of the 20 visuals). One WebGL2 context per picture: a scene
 * draws into a half-float picture; the engine adds glow, film tone and fine grain. No library, no download.
 *   Engine(canvas) -> G        G.shader / dots / lines / geo / tex / cam: what a scene draws with (scene = { A, B, glow, init(G), draw(G, state, t, dt) })
 *   stage(host, scene, opts) -> S   the runner every page uses. It draws only while the picture is on screen, the tab is in front and no
 *                              intro film plays; a slow phone gets fewer pixels, not fewer frames; Reduce Motion = one picture per change;
 *                              after 6 quiet seconds it draws 30 times a second (battery). No WebGL2 or a lost context: S = null / opts.lost(),
 *                              and the page keeps its still picture.
 *   S = { G, state, frames, poke(), redraw(), hold(on), destroy() }
 * Used by: home-d.js (glass doors), jarvis-mind.js (JARVIS), ../agency/melt.js (before and after). Tests: tests/test_hearts.cjs. */
const V = {
  sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul: (a, s) => [a[0] * s, a[1] * s, a[2] * s],
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  norm: a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, mix: (a, b, k) => a.map((x, i) => x + (b[i] - x) * k)
};
const mul4 = (a, b) => { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; };
export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), mix = (a, b, k) => a + (b - a) * k, ease = k => { k = clamp(k); return k * k * (3 - 2 * k); };
function rng(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

const LIB = `
#define PI 3.14159265
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+1.),f.x),f.y);}
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+1.),f.x),f.y),f.z);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*n2(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.1;a*=.5;}return s;}
float fbm3(vec3 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*n3(p);p=p*2.03+7.1;a*=.5;}return s;}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
float box(vec3 p,vec3 b,float r){vec3 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r;}
float cyl(vec3 p,float r,float h,float k){vec2 d=abs(vec2(length(p.xz),p.y))-vec2(r,h)+k;return min(max(d.x,d.y),0.)+length(max(d,0.))-k;}
float tor(vec3 p,float R,float r){return length(vec2(length(p.xz)-R,p.y))-r;}
float caps(vec3 p,vec3 a,vec3 b,float r){vec3 q=p-a,d=b-a;return length(q-d*clamp(dot(q,d)/dot(d,d),0.,1.))-r;}
float soft(float d,float w){return smoothstep(w,-w,d);}
`;
/* the studio every metal and glass thing stands in: black, two long soft boxes, a low rim in the page's own colour */
const ENV = `
uniform vec3 uA,uB;
vec3 env(vec3 d){
  vec3 c=vec3(.006,.008,.014)+uA*.035*smoothstep(-.6,.5,d.y);
  float a=atan(d.x,d.z);
  float b1=smoothstep(.42,.30,abs(a-.75))*smoothstep(.02,.16,d.y)*smoothstep(.96,.72,d.y);
  float b2=smoothstep(.30,.18,abs(a+1.25))*smoothstep(-.25,-.05,d.y)*smoothstep(.9,.6,d.y);
  float b3=smoothstep(.5,.2,length(d.xz-vec2(.1,-.25)))*step(0.,d.y);
  float rim=smoothstep(.10,.0,abs(d.y+.04))*(.35+.65*smoothstep(-1.,1.,sin(a*2.+.6)));
  return c+vec3(.92,.96,1.05)*b1*3.4+mix(uA,vec3(1),.35)*b2*2.6+vec3(1.,.98,.96)*b3*1.7+uB*rim*.55;
}
vec3 metal(vec3 rd,vec3 n,vec3 tint,float rough,float ao){
  vec3 r=reflect(rd,n);float f=pow(1.-max(dot(-rd,n),0.),5.);
  vec3 e=env(r);if(rough>.01){vec3 t=normalize(cross(r,vec3(.31,.9,.12))),b=cross(r,t);e=(e*2.+env(normalize(r+t*rough))+env(normalize(r-t*rough))+env(normalize(r+b*rough))+env(normalize(r-b*rough)))/6.;}
  return e*mix(tint,vec3(1),f)*ao;
}
`;
const HEAD = `#version 300 es
precision highp float;precision highp int;precision highp sampler2D;
`;
const FSV = HEAD + `out vec2 v;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);v=p;gl_Position=vec4(p*2.-1.,0,1);}`;

export function Engine(canvas) {
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' });
  if (!gl) return null;
  const half = gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float');
  gl.getExtension('OES_texture_float_linear');
  const IF = half ? gl.RGBA16F : gl.RGBA8, TY = half ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE;
  const G = { gl, V, mul4, clamp, mix, ease, rng, LIB, ENV, shift: .3, zoom: 1, W: 2, H: 2, A: [1, 1, 1], B: [1, 1, 1], t: 0 };
  function sh(type, src) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s; }
  G.prog = (vs, fs) => {
    const p = gl.createProgram(), a = sh(gl.VERTEX_SHADER, vs), b = sh(gl.FRAGMENT_SHADER, fs); gl.attachShader(p, a); gl.attachShader(p, b); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error((gl.getShaderInfoLog(a) || '') + (gl.getShaderInfoLog(b) || '') + (gl.getProgramInfoLog(p) || ''));
    const loc = {}; const L = n => n in loc ? loc[n] : (loc[n] = gl.getUniformLocation(p, n));
    return { p, use() { gl.useProgram(p); return this; }, f(n, ...v) { const l = L(n); if (l) gl['uniform' + v.length + 'f'](l, ...v); return this; }, i(n, v) { const l = L(n); if (l) gl.uniform1i(l, v); return this; },
      m(n, v) { const l = L(n); if (l) gl.uniformMatrix4fv(l, false, v); return this; }, fv(n, v, k) { const l = L(n); if (l) gl['uniform' + k + 'fv'](l, v); return this; }, tex(n, t, u) { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, t); return this.i(n, u); } };
  };
  G.tex = (src, o = {}) => {                       // src: canvas / image / {w,h,data:Float32Array (1 channel)}
    const t = o.into || gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, o.flip === false ? 0 : 1);
    if (src.data && src.w) { gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, 0); const u = new Uint8Array(src.w * src.h * 4); src.data.forEach((x, i) => { const v = Math.round(clamp(x) * 65535); u[i * 4] = v >> 8; u[i * 4 + 1] = v & 255; u[i * 4 + 3] = 255; }); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, src.w, src.h, 0, gl.RGBA, gl.UNSIGNED_BYTE, u); }
    else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, src);
    const near = !!src.data; const wr = o.repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE;
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wr); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wr);
    if (o.mip) gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, near ? gl.NEAREST : o.mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, near ? gl.NEAREST : gl.LINEAR); return t;
  };
  /* geometry: attribs = {name: [Float32Array, size]} */
  G.geo = (pr, at, o = {}) => {
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const bufs = {}; let n = 0;
    for (const k in at) { const [d, s, inst] = at[k]; const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d, o.dyn ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW); const l = gl.getAttribLocation(pr.p, k); if (l >= 0) { gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, s, gl.FLOAT, false, 0, 0); if (inst) gl.vertexAttribDivisor(l, 1); } bufs[k] = b; if (!inst) n = d.length / s; }
    let ib = null, ni = 0; if (o.idx) { ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, o.idx, gl.STATIC_DRAW); ni = o.idx.length; }
    gl.bindVertexArray(null);
    return { n, set(k, d) { gl.bindBuffer(gl.ARRAY_BUFFER, bufs[k]); gl.bufferData(gl.ARRAY_BUFFER, d, gl.DYNAMIC_DRAW); if (!at[k][2]) this.n = d.length / at[k][1]; },
      draw(mode, first, count, inst) { gl.bindVertexArray(vao); if (ib) { inst ? gl.drawElementsInstanced(mode, ni, gl.UNSIGNED_INT, 0, inst) : gl.drawElements(mode, count || ni, gl.UNSIGNED_INT, (first || 0) * 4); } else inst ? gl.drawArraysInstanced(mode, first || 0, count || this.n, inst) : gl.drawArrays(mode, first || 0, count == null ? this.n : count); gl.bindVertexArray(null); } };
  };
  G.blend = m => { if (m === 'add') { gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.depthMask(false); } else if (m === 'alpha') { gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); } else { gl.disable(gl.BLEND); gl.depthMask(true); } };
  G.depth = on => { on ? gl.enable(gl.DEPTH_TEST) : gl.disable(gl.DEPTH_TEST); };
  /* camera: fov is for the SHORTER side of the free picture area, the picture's centre sits G.shift above the middle */
  G.cam = (eye, at, fov = 40, up = [0, 1, 0]) => {
    const f = V.norm(V.sub(at, eye)), s = V.norm(V.cross(f, up)), u = V.cross(s, f), asp = G.W / G.H, base = 1 / Math.tan(fov * Math.PI / 360), k = Math.min(asp, .62) * G.zoom, n = .05, fr = 400;
    const sx = base * k / asp, sy = base * k;
    const view = new Float32Array([s[0], u[0], -f[0], 0, s[1], u[1], -f[1], 0, s[2], u[2], -f[2], 0, -V.dot(s, eye), -V.dot(u, eye), V.dot(f, eye), 1]);
    const P = new Float32Array([sx, 0, 0, 0, 0, sy, 0, 0, 0, -G.shift, (fr + n) / (n - fr), -1, 0, 0, 2 * fr * n / (n - fr), 0]);
    G.VP = mul4(P, view); G.eye = eye; G.right = s; G.up = u; G.fwd = f; G.sx = sx; G.sy = sy; return G.VP;
  };
  G.px = () => G.H * G.sy * .5;                    // pixels for 1 unit at distance 1
  G.proj = p => { const m = G.VP, w = m[3] * p[0] + m[7] * p[1] + m[11] * p[2] + m[15]; return [(m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12]) / w * .5 + .5, .5 - (m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13]) / w * .5, w]; };
  /* full-screen shader: body defines vec3 shade(vec2 uv, vec3 ro, vec3 rd) */
  const std = `uniform vec2 uRes;uniform float uT,uShift;uniform vec4 uP,uQ;uniform vec3 uEye,uR,uU,uF;uniform vec2 uS;in vec2 v;out vec4 o;vec2 gUv;vec3 halo(vec3 c,float s){return c*exp(-dot(gUv,gUv)*s);}`;
  G.shader = (body, o = {}) => {
    const p = G.prog(FSV, HEAD + std + LIB + ENV + body + `void main(){vec2 n=v*2.-1.;vec3 rd=normalize(uF+uR*(n.x/uS.x)+uU*((n.y-uShift)/uS.y));vec2 uv=vec2(n.x/uS.x,(n.y-uShift)/uS.y);gUv=uv;o=vec4(max(shade(uv,uEye,rd),0.),1.);}`), vao = gl.createVertexArray();
    return { p, draw(P = [0, 0, 0, 0], Q = [0, 0, 0, 0], ex) { p.use().f('uRes', G.W, G.H).f('uT', G.t).f('uShift', G.shift).f('uP', ...P).f('uQ', ...Q).f('uEye', ...G.eye).f('uR', ...G.right).f('uU', ...G.up).f('uF', ...G.fwd).f('uS', G.sx, G.sy).f('uA', ...G.A).f('uB', ...G.B); ex && ex(p); G.depth(false); G.blend(o.blend); gl.bindVertexArray(vao); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(null); G.blend(); } };
  };
  /* glowing dots: pos(3) col(3) size(1 = world size) */
  const PV = HEAD + `in vec3 pos,col;in float size;uniform mat4 VP;uniform float px,gain,minpx;out vec3 c;void main(){gl_Position=VP*vec4(pos,1);float s=size*px/gl_Position.w;gl_PointSize=clamp(s,minpx,220.);c=col*gain*min(1.,s*s/(minpx*minpx));}`;
  const PF = HEAD + `in vec3 c;out vec4 o;void main(){vec2 q=gl_PointCoord*2.-1.;float d=dot(q,q);if(d>1.)discard;float g=exp(-d*4.5)-.011;o=vec4(c*g*1.6,0);}`;
  let pp; G.dots = (pos, col, size, o) => { pp = pp || G.prog(PV, PF); const g = G.geo(pp, { pos: [pos, 3], col: [col, 3], size: [size, 1] }, o); return { g, set: (k, d) => g.set(k, d), draw(gain = 1, first, n) { pp.use().m('VP', G.VP).f('px', G.px()).f('gain', gain).f('minpx', Math.max(1.6, G.W / 402 * 1.1)); G.blend('add'); g.draw(gl.POINTS, first, n); G.blend(); } }; };
  /* thick glowing lines: list of {p:[[x,y,z]..], c:[r,g,b] or fn(k), w:world width}; uHead lights the first part 0..1 of each line and a bright spark at its head */
  const LV = HEAD + `in vec3 a,b;in vec4 e;in vec3 col;uniform mat4 VP;uniform vec2 res;uniform float px,minpx;out vec3 c;out float s;out float k;out float id;void main(){vec4 A=VP*vec4(a,1),B=VP*vec4(b,1);if(A.w<.05||B.w<.05){gl_Position=vec4(2,2,2,1);return;}vec2 d=(B.xy/B.w-A.xy/A.w)*res;d=length(d)<1e-4?vec2(1,0):normalize(d);vec4 P=e.x<.5?A:B;float w=e.z*px/P.w,m=max(w,minpx);vec2 q=(vec2(-d.y,d.x)*e.y+d*(e.x*2.-1.)*.35)*m;gl_Position=P+vec4(q/res*2.*P.w*.5,0,0);c=col*w/m;s=e.y;k=e.w;id=0.;}`;
  const LF = HEAD + `in vec3 c;in float s,k;uniform float head,gain,tail,spark;out vec4 o;void main(){if(k>head)discard;float g=exp(-s*s*5.)-.0067;float t=tail>0.?.12+.88*smoothstep(head-tail,head,k):1.;float h=spark*exp(-(head-k)*60.);o=vec4(c*g*gain*(t+h*5.),0);}`;
  let lp; G.lines = (list, o) => {
    lp = lp || G.prog(LV, LF);
    const build = list => { let n = 0; list.forEach(l => n += Math.max(0, l.p.length - 1)); const a = new Float32Array(n * 18), b = new Float32Array(n * 18), e = new Float32Array(n * 24), c = new Float32Array(n * 18); let i = 0; const Q = [[0, -1], [0, 1], [1, -1], [1, -1], [0, 1], [1, 1]];
      for (const l of list) for (let j = 0; j < l.p.length - 1; j++) for (const [x, y] of Q) { a.set(l.p[j], i * 3); b.set(l.p[j + 1], i * 3); const k = (j + x) / (l.p.length - 1); e.set([x, y, (typeof l.w === 'function' ? l.w(k) : l.w) * 2.2, k], i * 4); c.set(typeof l.c === 'function' ? l.c(k) : l.c, i * 3); i++; } return { a, b, e, c }; };
    const d = build(list), g = G.geo(lp, { a: [d.a, 3], b: [d.b, 3], e: [d.e, 4], col: [d.c, 3] }, o);
    return { g, update(list) { const d = build(list); g.set('a', d.a); g.set('b', d.b); g.set('e', d.e); g.set('col', d.c); }, draw(gain = 1, head = 1.01, tail = 0, spark = 0, first, n) { lp.use().m('VP', G.VP).f('res', G.W, G.H).f('px', G.px()).f('minpx', Math.max(1.5, G.W / 402)).f('head', head).f('gain', gain).f('tail', tail).f('spark', spark); G.blend('add'); g.draw(gl.TRIANGLES, first, n); G.blend(); } };
  };
  G.stars = (n = 900, R = 60, tint = [.75, .85, 1], seed = 5) => { const r = rng(seed), p = new Float32Array(n * 3), c = new Float32Array(n * 3), s = new Float32Array(n); for (let i = 0; i < n; i++) { const z = r() * 2 - 1, a = r() * 6.283, q = Math.sqrt(1 - z * z), b = Math.pow(r(), 6) * 1.6 + .10; p.set([q * Math.cos(a) * R, z * R, q * Math.sin(a) * R], i * 3); c.set([tint[0] * b, tint[1] * b, tint[2] * b], i * 3); s[i] = R * (.0035 + .004 * r()); } return G.dots(p, c, s); };
  /* targets */
  let ms, dep, msF, sc, scF, lv = [];
  const mk = (w, h) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, IF, w, h); for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, f, w, h }; };
  const kill = x => { gl.deleteTexture(x.t); gl.deleteFramebuffer(x.f); };
  G.size = (w, h) => {
    w = Math.max(16, Math.round(w)); h = Math.max(16, Math.round(h)); if (w === G.W && h === G.H && sc) return; G.W = canvas.width = w; G.H = canvas.height = h;
    if (sc) { kill(sc); lv.forEach(kill); gl.deleteRenderbuffer(ms); gl.deleteRenderbuffer(dep); gl.deleteFramebuffer(msF); }
    sc = mk(w, h); scF = sc.f; lv = []; let a = w, b = h; for (let i = 0; i < 6; i++) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); lv.push(mk(a, b)); }
    const S = Math.min(4, gl.getParameter(gl.MAX_SAMPLES)); msF = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, msF);
    ms = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, ms); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, S, IF, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, ms);
    dep = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, dep); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, S, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, dep);
    G.msOK = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
  };
  const down = G.prog(FSV, HEAD + `in vec2 v;uniform sampler2D s;uniform vec2 px;uniform float first;out vec4 o;void main(){vec3 a=texture(s,v).rgb*4.;vec3 c=a;for(int i=0;i<4;i++){vec2 d=vec2(i<2?-1.:1.,(i&1)==0?-1.:1.);c+=texture(s,v+d*px).rgb*2.;}for(int i=0;i<4;i++){vec2 d=i==0?vec2(2,0):i==1?vec2(-2,0):i==2?vec2(0,2):vec2(0,-2);c+=texture(s,v+d*px).rgb;}c/=16.;if(first>.5){float l=max(c.r,max(c.g,c.b));c*=smoothstep(.25,1.1,l);c=min(c,vec3(24));}o=vec4(c,1);}`);
  const up = G.prog(FSV, HEAD + `in vec2 v;uniform sampler2D s;uniform vec2 px;uniform float k;out vec4 o;void main(){vec3 c=texture(s,v).rgb*4.;for(int i=0;i<4;i++){vec2 d=vec2(i<2?-1.:1.,(i&1)==0?-1.:1.);c+=texture(s,v+d*px).rgb;vec2 e=i==0?vec2(1,0):i==1?vec2(-1,0):i==2?vec2(0,1):vec2(0,-1);c+=texture(s,v+e*px).rgb*2.;}o=vec4(c/16.*k,1);}`);
  const fin = G.prog(FSV, HEAD + LIB + `in vec2 v;uniform sampler2D s,b;uniform float glow,expo,t,sharp;uniform vec2 res;out vec4 o;
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec2 q=v-.5;vec2 ca=q*dot(q,q)*.0035;vec3 c=vec3(texture(s,v-ca).r,texture(s,v).g,texture(s,v+ca).b)+texture(b,v).rgb*glow;c*=expo;c=aces(c);c=pow(c,vec3(1./2.2));c*=1.-.28*smoothstep(.35,.95,length(q*vec2(1.05,.95)));float n=h21(gl_FragCoord.xy+fract(t)*61.)+h21(gl_FragCoord.xy*1.7+fract(t)*37.)-1.;o=vec4(c+n*(.006+.014*c*(1.-c)),1);}`);
  const vao0 = gl.createVertexArray(); const tri = () => { gl.bindVertexArray(vao0); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(null); };
  G.frame = (scene, st, t, dt) => {
    G.t = t; G.A = scene.A || [.4, .75, 1]; G.B = scene.B || G.A; const useMS = scene.ms !== false && G.msOK;
    gl.bindFramebuffer(gl.FRAMEBUFFER, useMS ? msF : scF); gl.viewport(0, 0, G.W, G.H); gl.depthMask(true); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    scene.draw(G, st, t, dt);
    G.blend(); G.depth(false);
    if (useMS) { gl.bindFramebuffer(gl.READ_FRAMEBUFFER, msF); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, scF); gl.blitFramebuffer(0, 0, G.W, G.H, 0, 0, G.W, G.H, gl.COLOR_BUFFER_BIT, gl.NEAREST); }
    let src = sc; down.use(); lv.forEach((l, i) => { gl.bindFramebuffer(gl.FRAMEBUFFER, l.f); gl.viewport(0, 0, l.w, l.h); down.tex('s', src.t, 0).f('px', 1 / src.w, 1 / src.h).f('first', i ? 0 : 1); tri(); src = l; });
    up.use(); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); for (let i = lv.length - 1; i > 0; i--) { gl.bindFramebuffer(gl.FRAMEBUFFER, lv[i - 1].f); gl.viewport(0, 0, lv[i - 1].w, lv[i - 1].h); up.tex('s', lv[i].t, 0).f('px', 1 / lv[i].w, 1 / lv[i].h).f('k', .85); tri(); } gl.disable(gl.BLEND);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, G.W, G.H); fin.use().tex('s', sc.t, 0).tex('b', lv[0].t, 1).f('glow', scene.glow == null ? .32 : scene.glow).f('expo', scene.expo || 1).f('t', t).f('res', G.W, G.H); tri();
  };
  return G;
}

/* ------------------------------------------------------------------ the runner */
const ROOT = document.documentElement;
const still = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches || ROOT.dataset.fx === 'off'; } catch (e) { return false; } };
export function stage(host, scene, o = {}) {
  const cv = document.createElement('canvas'); cv.className = 'hs-gl'; cv.setAttribute('aria-hidden', 'true'); let G = null;
  try { G = Engine(cv); } catch (e) { G = null; } if (!G) return null;
  const state = o.state || {}, S = { G, cv, state, frames: 0, q: 1, still: still(), poke, redraw, hold, destroy };
  let raf = 0, t = o.t || 0, prev = 0, lastDraw = 0, busy = 0, slow = 0, dead = false, seen = true, held = false, fit = true, dirty = true;
  try { scene.init(G, state); } catch (e) { if (window.console) console.warn('hs-gl', e); return null; }
  G.still = S.still; host.append(cv);
  const film = () => ROOT.classList.contains('forge-on') || ROOT.classList.contains('oly-intro-on');
  const can = () => !dead && !held && seen && !document.hidden && !(film() && !o.underFilm);
  function size() { const w = cv.offsetWidth || host.clientWidth, h = cv.offsetHeight || host.clientHeight; if (!w || !h) return false; const d = Math.min(o.dpr || 2, window.devicePixelRatio || 1) * S.q; G.size(w * d, h * d); S.w = w; S.h = h; fit = false; return true; }
  function paint(dt) { if ((fit || !S.w) && !size()) return; G.frame(scene, state, t, dt); S.frames++; if (!cv.dataset.on) { cv.dataset.on = '1'; if (o.first) o.first(S); } }
  function loop(now) {
    raf = 0; if (!can()) { prev = 0; return; }
    if (S.still) { if (dirty) { dirty = false; t = 6; paint(.5); } return; }
    const gap = prev ? now - prev : 16; prev = now; const quiet = now - busy > 6000 && !(scene.busy && scene.busy(state));
    if (!quiet || now - lastDraw > 30) { const dt = Math.min(.05, (now - (lastDraw || now - 16)) / 1000); lastDraw = now; t += dt; paint(dt); }
    if (gap > 24 && gap < 200) { if (++slow > 24) { slow = 0; if (S.q > .5) { S.q = Math.max(.5, S.q * .84); fit = true; } } } else if (slow > 0) slow -= .5;
    raf = requestAnimationFrame(loop);
  }
  const kick = () => { if (!raf && can()) { prev = 0; lastDraw = 0; raf = requestAnimationFrame(loop); } };
  function poke() { busy = performance.now(); dirty = true; kick(); }
  function redraw() { dirty = true; kick(); }
  function hold(on) { held = on; if (!on) poke(); }
  const io = 'IntersectionObserver' in window ? new IntersectionObserver((e) => { seen = e[e.length - 1].isIntersecting; if (seen) redraw(); }) : null; if (io) io.observe(host);
  const ro = 'ResizeObserver' in window ? new ResizeObserver(() => { fit = true; redraw(); }) : null; if (ro) ro.observe(host);
  const vis = () => redraw(); document.addEventListener('visibilitychange', vis);
  const mo = new MutationObserver(() => { const s = still(); if (s !== S.still) { S.still = G.still = s; } redraw(); }); mo.observe(ROOT, { attributes: true, attributeFilter: ['class', 'data-fx', 'data-scheme'] });
  cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); destroy(); if (o.lost) o.lost(); });
  function destroy() { if (dead) return; dead = true; cancelAnimationFrame(raf); if (io) io.disconnect(); if (ro) ro.disconnect(); mo.disconnect(); document.removeEventListener('visibilitychange', vis); cv.remove(); }
  poke(); return S;
}
