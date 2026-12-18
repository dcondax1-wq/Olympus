/* DASHBOARD INTROS KIT (day-1217-intronew): the shared player for the Money and Agency intros (money-a.html, agency-a.html).
 * Owner 12-17: an intro for each dashboard; 12-18: "one of the dashboards doesn't have an intro" (Money and Agency had none), "a little laggy".
 * Built to stay at 60 fps on an iPhone: raw WebGL (no three.js), ONE instanced shape batch (rounded boxes: fill, outline, dashes,
 * stripes, soft glow; a few dozen per frame, six upload buffers in turn; a big outline is drawn as four edge strips, not a full quad)
 * and an optional point field whose motion lives in its own vertex shader (no per-frame upload). Once the scene's picture is final
 * (build() returns still: s) the canvas is left alone: no clear, no draw, nothing for the compositor to take each frame.
 * Text is DOM over the canvas, moved by transform / opacity only (hidden while at opacity 0); numbers are digit strips.
 * Perf patterns shared with the trading / planner / JARVIS kits (12-18): a warm-up before intro-start (every program runs, every buffer
 * fills) whose one GPU-synced busy frame picks the tier once (full: dpr <= 2; lite: 1.5; lite 2: 1; ?tier=lite|lite2 forces one; no MSAA
 * at any tier: every shape is anti-aliased in its own shader); a median frame over 40 ms between 0.2 s and 1.2 s steps down once; the
 * film clock starts at the first drawn frame (performance.now), so a long task before it is no jump. window.__intro = {t0, tier, warmMs}.
 * Theme-native: the intro is drawn in the page's OWN colours on the page's OWN background (both read from the page under the frame),
 * and its last frame is the page's own panel in its place, so the dissolve into the page shows no flash, dark or light.
 *
 * A scene module calls run({ id, dur, bg: {dark, light}, load, build }):
 *   load(ctx)        -> the data, or null (= done at once). The REAL numbers only, fetched within ctx.left() (the 1.2 s budget).
 *   build(ctx, data) -> { frame(t), dur?, still?, busy?, dispose? }. frame(t) draws exactly t (0..dur): no clock, no Math.random (H.rng);
 *                    still = the time from which the canvas picture no longer changes (text may still move); busy = its heaviest moment
 *                    (the frame the warm-up times to pick the tier).
 * ctx: w, h, dpr, safe {top, bottom}, g (the shape batch), field(vs, fs, attrs, n) (a point field), ov (text: txt, rich, num, clone),
 *   P (the page window or null), page (reads the page: q, cs, v, rect), left() (ms left of the data budget), waitFor(pred, ms).
 * Protocol (TRADING_NOTES.md): {dr:'intro-start'} on the first drawn frame; {dr:'intro-done', id} at the end, on three quick taps / Esc,
 *   and at once on reduced motion, no WebGL, no data, a lost context, or no first frame within 3 s. Both posted to location.origin.
 * Modes: framed (normal), standalone (a Play again button), ?rec=1 film (window.F(t), window.READY), ?theme=light|dark, ?tier=lite|lite2.
 * Skip (owner 2026-12-18: "don't have the tap to skip showing ... if I tap 3 times then it skips with no message on the screen"): nothing
 *   on screen says skip; three quick taps (each within 450 ms of the last, all inside 1 s) end it silently, one or two do nothing; Esc too.
 */
const W = window, DOC = document;
export const Q = new URLSearchParams(location.search);
export const REC = Q.has('rec');
export const THEME = Q.get('theme') === 'light' ? 'light' : 'dark';
export const OUT = 0.32;                                   // the dissolve into the page (s)
const FRAMED = W.parent !== W;
/** the page under the frame (same origin), or null when the intro is opened on its own */
export const P = (() => { try { return FRAMED && W.parent.document && W.parent.document.body ? W.parent : null; } catch (e) { return null; } })();
const RATIO = () => W.devicePixelRatio || 1;

/* ------------------------------------------------------------------ helpers */
export const H = {
  clamp: (x, a, b) => (x < a ? a : x > b ? b : x),
  k: (t, a, b) => (t <= a ? 0 : t >= b ? 1 : (t - a) / (b - a)),
  lerp: (a, b, k) => a + (b - a) * k,
  eo: (k) => { const u = 1 - k; return 1 - u * u * u; },
  eo5: (k) => { const u = 1 - k; return 1 - u * u * u * u * u; },
  ei: (k) => k * k * k,
  eio: (k) => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2),
  back: (k) => { const u = k - 1; return 1 + 2.4 * u * u * u + 1.4 * u * u; },
  /** the k where eio(k) = v (a scan line's position back to its time) */
  eioInv: (v) => (v <= 0 ? 0 : v >= 1 ? 1 : v < 0.5 ? Math.cbrt(v / 4) : 1 - Math.cbrt(2 * (1 - v)) / 2),
  rng(seed) { let s = (seed >>> 0) || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; },
};

/* ------------------------------------------------------------------ colours: [r, g, b, a] in 0..1 */
let C2 = null;
/** any CSS colour (hex, rgb(), rgba(), a name) -> [r, g, b, a], else fb (also when it does not parse) */
export function rgba(s, fb) {
  const v = String(s == null ? '' : s).trim();
  if (!v) return fb || null;
  try {
    if (!C2) C2 = DOC.createElement('canvas').getContext('2d');
    C2.fillStyle = '#000'; C2.fillStyle = v; const a = C2.fillStyle;
    C2.fillStyle = '#fff'; C2.fillStyle = v; if (C2.fillStyle !== a) return fb || null;   // ignored = not a colour
    let m = /^#([0-9a-f]{6})$/i.exec(a);
    if (m) { const n = parseInt(m[1], 16); return [(n >> 16) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255, 1]; }
    m = /^rgba?\(([^)]+)\)$/.exec(a);
    if (m) { const p = m[1].split(/[\s,/]+/).filter(Boolean).map(parseFloat); if (p.length >= 3) return [p[0] / 255, p[1] / 255, p[2] / 255, p.length > 3 ? p[3] : 1]; }
  } catch (e) { /* */ }
  return fb || null;
}
export function mixTo(o, a, b, k) { o[0] = a[0] + (b[0] - a[0]) * k; o[1] = a[1] + (b[1] - a[1]) * k; o[2] = a[2] + (b[2] - a[2]) * k; o[3] = a[3] + (b[3] - a[3]) * k; return o; }
export const mix = (a, b, k) => mixTo([0, 0, 0, 0], a, b, k);
export const css = (c) => 'rgba(' + Math.round(c[0] * 255) + ',' + Math.round(c[1] * 255) + ',' + Math.round(c[2] * 255) + ',' + +c[3].toFixed(3) + ')';

/* ------------------------------------------------------------------ the page under the frame (read once, before the intro starts) */
export const page = {
  q(sel) { try { return P ? P.document.querySelector(sel) : null; } catch (e) { return null; } },
  cs(el) { try { return el ? P.getComputedStyle(el) : null; } catch (e) { return null; } },
  v(cs, name) { try { return cs ? cs.getPropertyValue(name).trim() : ''; } catch (e) { return ''; } },
  rect(el) {
    try { const r = el && el.getBoundingClientRect(); return r && r.width > 0 && r.height > 0 ? { x: r.left, y: r.top, w: r.width, h: r.height } : null; } catch (e) { return null; }
  },
  /** the notch / home bar insets: env() reads 0 inside a frame, so they are measured on the page */
  safe() {
    const s = { top: 0, bottom: 0 };
    if (!P) return s;
    try {
      const d = P.document, e = d.createElement('div');
      e.style.cssText = 'position:fixed;left:0;top:0;width:0;height:0;visibility:hidden;pointer-events:none;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)';
      d.body.appendChild(e); const c = P.getComputedStyle(e); s.top = parseFloat(c.paddingTop) || 0; s.bottom = parseFloat(c.paddingBottom) || 0; e.remove();
    } catch (e) { /* */ }
    return s;
  },
};

/* ------------------------------------------------------------------ data */
/** JSON or null, never longer than ms (the body read is cut too) */
export async function getJSON(url, ms, cache) {
  const ac = typeof AbortController === 'function' ? new AbortController() : null;
  const tm = setTimeout(() => { if (ac) ac.abort(); }, Math.max(1, ms || 1200));
  try { const r = await fetch(url, ac ? { cache: cache || 'no-store', signal: ac.signal } : { cache: cache || 'no-store' }); return r.ok ? await r.json() : null; } catch (e) { return null; } finally { clearTimeout(tm); }
}
export const within = (p, ms) => Promise.race([Promise.resolve(p).catch(() => null), new Promise((r) => setTimeout(() => r(null), Math.max(0, ms)))]);
export function waitFor(pred, ms) {
  return new Promise((res) => {
    const end = performance.now() + Math.max(0, ms);
    (function tick() { let ok = false; try { ok = !!pred(); } catch (e) { /* */ } if (ok || performance.now() >= end) res(ok); else setTimeout(tick, 40); })();
  });
}

/* ------------------------------------------------------------------ WebGL: the shape batch and the point field */
/* one instance = a box (centre, half size, radius) drawn as a fill or an outline, with an optional soft glow (exp falloff), an optional
   dash pattern (along x, along y, or 45-degree stripes) and premultiplied alpha; optionally only a part of its quad (an edge strip of a
   big outline: the shape stays the whole box, the pixels in its middle are never shaded). 20 floats. */
const SVS = 'attribute vec2 q;attribute vec4 a;attribute vec4 b;attribute vec4 c;attribute vec4 e;attribute vec4 f;uniform vec2 V;'
  + 'varying vec2 vp;varying vec2 vh;varying vec4 vb;varying vec4 vc;varying vec4 ve;'
  + 'void main(){vec2 x=a.zw+b.z*4.5+1.0;vec2 lo=-x;vec2 hi=x;if(f.z>f.x){lo=max(f.xy,-x);hi=min(f.zw,x);}'
  + 'vp=mix(lo,hi,q*0.5+0.5);vh=a.zw;vb=b;vc=c;ve=e;vec2 p=a.xy+vp;'
  + 'gl_Position=vec4(p.x/V.x*2.0-1.0,1.0-p.y/V.y*2.0,0.0,1.0);}';
const SFS = 'precision highp float;uniform float D;varying vec2 vp;varying vec2 vh;varying vec4 vb;varying vec4 vc;varying vec4 ve;'
  + 'void main(){vec2 q=abs(vp)-vh+vb.x;float d=length(max(q,0.0))+min(max(q.x,q.y),0.0)-vb.x;'
  + 'float s=vb.y>0.0?abs(d+vb.y*0.5)-vb.y*0.5:d;float v=clamp(0.5-s*D,0.0,1.0);'
  + 'if(ve.x>0.0&&ve.y<0.999){float u=ve.z<0.5?vp.x+vh.x:(ve.z<1.5?vp.y+vh.y:(vp.x+vp.y)*0.7071068);u=mod(u+ve.w,ve.x);'
  + 'v*=clamp((ve.x*ve.y-u)*D+0.5,0.0,1.0)*clamp(u*D+0.5,0.0,1.0);}'
  + 'float g=vb.z>0.0?vb.w*exp(-max(s,0.0)/vb.z):0.0;float al=v*vc.a;al+=g*(1.0-al);'
  + 'if(al<0.003)discard;gl_FragColor=vec4(vc.rgb*al,al);}';

function compile(gl, vs, fs) {
  const p = gl.createProgram();
  [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].forEach(([t, src]) => { const s = gl.createShader(t); gl.shaderSource(s, src); gl.compileShader(s); gl.attachShader(p, s); gl.deleteShader(s); });
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('intro: shader ' + (gl.getProgramInfoLog(p) || ''));
  return p;
}

function mkGL(canvas) {
  const o = { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, stencil: false, preserveDrawingBuffer: REC, powerPreference: 'default' };
  let gl = null, v2 = false, div, drawI;
  try { gl = canvas.getContext('webgl2', o); v2 = !!gl; } catch (e) { gl = null; }
  if (gl) { div = (i, d) => gl.vertexAttribDivisor(i, d); drawI = (m, f, c, n) => gl.drawArraysInstanced(m, f, c, n); }
  else {
    try { gl = canvas.getContext('webgl', o) || canvas.getContext('experimental-webgl', o); } catch (e) { gl = null; }
    const x = gl && gl.getExtension('ANGLE_instanced_arrays');
    if (!x) return null;
    div = (i, d) => x.vertexAttribDivisorANGLE(i, d); drawI = (m, f, c, n) => x.drawArraysInstancedANGLE(m, f, c, n);
  }
  let hp = false; try { const f = gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER, gl.HIGH_FLOAT); hp = !!(f && f.precision > 0); } catch (e) { /* */ }
  gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  return { gl, v2, hp, div, drawI };
}

function mkBatch(G, cap) {
  const gl = G.gl, pr = compile(gl, SVS, G.hp ? SFS : SFS.replace('highp', 'mediump'));
  const lq = gl.getAttribLocation(pr, 'q'), la = ['a', 'b', 'c', 'e', 'f'].map((n) => gl.getAttribLocation(pr, n)), NF = 20;
  const uV = gl.getUniformLocation(pr, 'V'), uD = gl.getUniformLocation(pr, 'D');
  const qb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, qb); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const ring = []; for (let i = 0; i < 6; i++) { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, cap * NF * 4, gl.DYNAMIC_DRAW); ring.push(b); }
  const f = new Float32Array(cap * NF);
  let n = 0, ri = 0;
  const B = {
    get n() { return n; },
    begin() { n = 0; return B; },
    /** centre, half size, radius, outline width (0 = fill), glow width, glow strength, colour, alpha, dash period, on share, mode (0 x, 1 y, 2 stripes),
        phase; then optionally the part of the quad to draw (x0, y0, x1, y1 from the centre; none = all of it) */
    push(cx, cy, hw, hh, r, sw, gw, gi, C, al, dp, dd, dm, ph, q0, q1, q2, q3) {
      if (n >= cap) return; const o = n++ * NF;
      f[o] = cx; f[o + 1] = cy; f[o + 2] = hw; f[o + 3] = hh; f[o + 4] = r; f[o + 5] = sw; f[o + 6] = gw; f[o + 7] = gi;
      f[o + 8] = C[0]; f[o + 9] = C[1]; f[o + 10] = C[2]; f[o + 11] = C[3] * al; f[o + 12] = dp; f[o + 13] = dd; f[o + 14] = dm; f[o + 15] = ph;
      f[o + 16] = q0 || 0; f[o + 17] = q1 || 0; f[o + 18] = q2 || 0; f[o + 19] = q3 || 0;
    },
    /** a filled box (top-left x, y), optional radius and glow (gi = glow strength at alpha 1) */
    box(x, y, w, h, C, al, r, gw, gi) { if (al > 0.002 && w > 0 && h > 0) B.push(x + w / 2, y + h / 2, w / 2, h / 2, r || 0, 0, gw || 0, (gi || 0) * al * C[3], C, al, 0, 1, 0, 0); },
    /** glow only (a soft light), strength al. hollow: its middle is covered (a shadow under an opaque card), so a big one is drawn as
        four edge strips around it */
    halo(x, y, w, h, C, al, gw, r, hollow) {
      if (!(al > 0.002 && w >= 0 && h >= 0)) return;
      r = r || 0; const hw = w / 2, hh = h / 2, cx = x + hw, cy = y + hh, gi = al * C[3], m = gw * 4.5 + 1, bd = r + 1.5;
      if (!hollow || w * h < 9000 || bd * 2.5 >= Math.min(w, h)) { B.push(cx, cy, hw, hh, r, 0, gw, gi, C, 0, 0, 1, 0, 0); return; }
      B.push(cx, cy, hw, hh, r, 0, gw, gi, C, 0, 0, 1, 0, 0, -hw - m, -hh - m, hw + m, -hh + bd);
      B.push(cx, cy, hw, hh, r, 0, gw, gi, C, 0, 0, 1, 0, 0, -hw - m, hh - bd, hw + m, hh + m);
      B.push(cx, cy, hw, hh, r, 0, gw, gi, C, 0, 0, 1, 0, 0, -hw - m, -hh + bd, -hw + bd, hh - bd);
      B.push(cx, cy, hw, hh, r, 0, gw, gi, C, 0, 0, 1, 0, 0, hw - bd, -hh + bd, hw + m, hh - bd);
    },
    /** an outline sw wide, inside the box; a big one is drawn as four edge strips (its middle is never shaded) */
    frame(x, y, w, h, C, al, sw, r, gw, gi) {
      if (!(al > 0.002 && w > 0 && h > 0)) return;
      sw = sw || 1; r = r || 0; gw = gw || 0; gi = (gi || 0) * al * C[3];
      const hw = w / 2, hh = h / 2, cx = x + hw, cy = y + hh, m = gw * 4.5 + 1, bd = Math.max(r, sw + gw * 4.5) + 1.5;
      if (w * h < 9000 || bd * 2.5 >= Math.min(w, h)) { B.push(cx, cy, hw, hh, r, sw, gw, gi, C, al, 0, 1, 0, 0); return; }
      B.push(cx, cy, hw, hh, r, sw, gw, gi, C, al, 0, 1, 0, 0, -hw - m, -hh - m, hw + m, -hh + bd);          // top
      B.push(cx, cy, hw, hh, r, sw, gw, gi, C, al, 0, 1, 0, 0, -hw - m, hh - bd, hw + m, hh + m);            // bottom
      B.push(cx, cy, hw, hh, r, sw, gw, gi, C, al, 0, 1, 0, 0, -hw - m, -hh + bd, -hw + bd, hh - bd);        // left
      B.push(cx, cy, hw, hh, r, sw, gw, gi, C, al, 0, 1, 0, 0, hw - bd, -hh + bd, hw + m, hh - bd);          // right
    },
    /** a filled box cut by a dash pattern: period, on share (1 = solid), mode 0 along x / 1 along y / 2 45-degree stripes */
    dash(x, y, w, h, C, al, per, on, mode, ph, gw, gi) { if (al > 0.002 && w > 0 && h > 0) B.push(x + w / 2, y + h / 2, w / 2, h / 2, 0, 0, gw || 0, (gi || 0) * al * C[3], C, al, per, on, mode || 0, ph || 0); },
    flush() {
      if (!n || S.hold) { n = 0; return; }
      gl.useProgram(pr); gl.uniform2f(uV, S.w, S.h); gl.uniform1f(uD, S.dpr);
      const buf = ring[ri = (ri + 1) % ring.length];
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      if (G.v2) gl.bufferSubData(gl.ARRAY_BUFFER, 0, f, 0, n * NF); else gl.bufferSubData(gl.ARRAY_BUFFER, 0, f.subarray(0, n * NF));
      gl.bindBuffer(gl.ARRAY_BUFFER, qb); gl.enableVertexAttribArray(lq); gl.vertexAttribPointer(lq, 2, gl.FLOAT, false, 0, 0); G.div(lq, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      for (let i = 0; i < la.length; i++) { const L = la[i]; if (L < 0) continue; gl.enableVertexAttribArray(L); gl.vertexAttribPointer(L, 4, gl.FLOAT, false, NF * 4, i * 16); G.div(L, 1); }
      G.drawI(gl.TRIANGLE_STRIP, 0, 4, n);
      for (let i = 0; i < la.length; i++) { const L = la[i]; if (L < 0) continue; G.div(L, 0); gl.disableVertexAttribArray(L); }
      gl.disableVertexAttribArray(lq);
      n = 0;
    },
    dispose() { try { ring.forEach((b) => gl.deleteBuffer(b)); gl.deleteBuffer(qb); gl.deleteProgram(pr); } catch (e) { /* */ } },
  };
  return B;
}

/** a point field: static attributes {name: [Float32Array, size]} uploaded once; the motion lives in the vertex shader (uniform T) */
function mkField(G, vs, fs, attrs, n) {
  const gl = G.gl, pr = compile(gl, vs, G.hp ? fs : fs.replace('highp', 'mediump'));
  const list = Object.keys(attrs).map((k) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, attrs[k][0], gl.STATIC_DRAW); return { loc: gl.getAttribLocation(pr, k), b, size: attrs[k][1] }; });
  const U = {};
  const Fd = {
    u(name) { if (!(name in U)) U[name] = gl.getUniformLocation(pr, name); return U[name]; },
    /** use the program (V, D set); then set your uniforms on the returned gl and call draw() */
    use() { gl.useProgram(pr); gl.uniform2f(Fd.u('V'), S.w, S.h); gl.uniform1f(Fd.u('D'), S.dpr); return gl; },
    draw() {
      if (S.hold) return;
      for (let i = 0; i < list.length; i++) { const a = list[i]; if (a.loc < 0) continue; gl.bindBuffer(gl.ARRAY_BUFFER, a.b); gl.enableVertexAttribArray(a.loc); gl.vertexAttribPointer(a.loc, a.size, gl.FLOAT, false, 0, 0); G.div(a.loc, 0); }
      gl.drawArrays(gl.POINTS, 0, n);
      for (let i = 0; i < list.length; i++) if (list[i].loc >= 0) gl.disableVertexAttribArray(list[i].loc);
    },
    dispose() { try { list.forEach((a) => gl.deleteBuffer(a.b)); gl.deleteProgram(pr); } catch (e) { /* */ } },
  };
  return Fd;
}

/* ------------------------------------------------------------------ DOM text over the canvas (transform / opacity only) */
function mkOv(host) {
  const snap = (v) => { const r = RATIO(); return Math.round(v * r) / r; };
  function wrap(el) {
    const T = { el, w: 0, h: 0, x: NaN, y: NaN, o: -1, v: false };
    T.size = () => { T.w = el.offsetWidth; T.h = el.offsetHeight; return T; };
    /** place at x, y (CSS px of the frame = of the page) with opacity o; writes only what changed */
    T.put = (x, y, o) => {
      o = o <= 0.004 ? 0 : o >= 0.996 ? 1 : Math.round(o * 500) / 500;
      if (o !== T.o) {                                                   // a layer at 0 is hidden: nothing to paint or composite
        T.o = o;
        if (o) { if (!T.v) { T.v = true; el.style.visibility = 'visible'; } el.style.opacity = o === 1 ? '1' : String(o); }
        else if (T.v) { T.v = false; el.style.visibility = 'hidden'; }
      }
      if (!o) return T;
      x = snap(x); y = snap(y);
      if (x !== T.x || y !== T.y) { T.x = x; T.y = y; el.style.transform = 'translate3d(' + x + 'px,' + y + 'px,0)'; }
      return T;
    };
    return T;
  }
  const mk = (cssText) => { const d = DOC.createElement('div'); d.className = 'tx'; if (cssText) d.style.cssText = cssText; host.appendChild(d); return d; };
  return {
    /** plain text */
    txt(text, cssText) { const d = mk(cssText); d.textContent = text; return wrap(d); },
    /** text in parts: [[text, extra css], ...] */
    rich(parts, cssText) { const d = mk(cssText); parts.forEach(([s, c]) => { const sp = DOC.createElement('span'); sp.textContent = s; if (c) sp.style.cssText = c; d.appendChild(sp); }); return wrap(d); },
    /** a number whose digits roll up from blank to their value: spin(t, t0, dur, lag). punct = extra css for its commas */
    num(str, cssText, lh, punct) {
      const d = mk((cssText || '') + ';height:' + lh + 'px;line-height:' + lh + 'px'), cols = [];
      for (const ch of String(str)) {
        if (ch >= '0' && ch <= '9') {
          const c = DOC.createElement('span'); c.className = 'dc'; c.style.height = lh + 'px';
          const s = DOC.createElement('span'); s.className = 'ds'; s.textContent = '\u2007\n0\n1\n2\n3\n4\n5\n6\n7\n8\n9\n0';
          c.appendChild(s); d.appendChild(c); cols.push({ s, d: ch.charCodeAt(0) - 48, y: 0 });
        } else { const g = DOC.createElement('span'); g.textContent = ch; if (punct && ch === ',') g.style.cssText = punct; d.appendChild(g); }
      }
      const T = wrap(d);
      T.spin = (t, t0, dur, lag) => {
        if (!T.o) return T;                                                 // hidden: the strips move when it shows (stateless in t)
        for (let i = 0; i < cols.length; i++) {
          const c = cols[i], k = H.k(t, t0 + i * lag, t0 + i * lag + dur);
          const pos = -1 + (c.d + 11) * H.eo5(k);                           // -1 = blank, then one turn and the digit
          const cell = pos < 0 ? pos + 1 : 1 + (pos % 10);
          const y = -snap(cell * lh);
          if (y !== c.y) { c.y = y; c.s.style.transform = 'translate3d(0,' + y + 'px,0)'; }
        }
        return T;
      };
      return T;
    },
    /** a copy of one of the page's own text elements, styled as the page computes it, placed where it is (the hand-off) */
    clone(el) {
      const r = page.rect(el), cs = page.cs(el);
      if (!r || !cs || cs.visibility === 'hidden' || cs.display === 'none') return null;
      const d = mk('');
      ['fontFamily', 'fontSize', 'fontWeight', 'fontStyle', 'letterSpacing', 'lineHeight', 'textTransform', 'color', 'fontVariantNumeric', 'fontFeatureSettings',
        'textAlign', 'textShadow', 'paddingTop', 'paddingRight', 'paddingBottom', 'paddingLeft', 'backgroundColor', 'boxShadow', 'borderRadius',
        'alignItems', 'justifyContent', 'columnGap', 'whiteSpace', 'textOverflow'].forEach((k) => { try { if (cs[k]) d.style[k] = cs[k]; } catch (e) { /* */ } });
      d.style.display = /flex/.test(cs.display) ? 'flex' : 'block'; d.style.boxSizing = 'border-box'; d.style.overflow = 'hidden';
      d.style.width = r.w + 'px'; d.style.height = r.h + 'px';
      el.childNodes.forEach((n) => {
        if (n.nodeType === 3) d.appendChild(DOC.createTextNode(n.nodeValue));
        else if (n.nodeType === 1) { const c = page.cs(n), s = DOC.createElement('span'); s.textContent = n.textContent; if (c) { s.style.color = c.color; s.style.fontWeight = c.fontWeight; } d.appendChild(s); }
      });
      const T = wrap(d); T.x0 = r.x; T.y0 = r.y; T.w = r.w; T.h = r.h; return T;
    },
  };
}

/* ------------------------------------------------------------------ the player */
/* the tiers: 0 full (dpr <= 2), 1 lite (dpr <= 1.5), 2 lite 2 (dpr 1: a very slow or software GPU) */
const TIER_DPR = [2, 1.5, 1];
const S = { w: 1, h: 1, dpr: 1, tier: Q.get('tier') === 'lite2' ? 2 : Q.get('tier') === 'lite' ? 1 : 0, get lite() { return this.tier > 0; },
  t0: 0, frames: 0, lo: -1, dur: 4, still: Infinity, busy: 1, held: false, hold: false, warmMs: 0 };
let say = () => {}, finished = false;
/* three quick taps skip (owner 12-18): each within 450 ms of the last, all inside 1 s; a second finger of the same touch is not a tap */
let taps = [];
function tap3(e) {
  if (e && e.isPrimary === false) return false;
  const n = (e && e.timeStamp) || performance.now();
  if (taps.length && n - taps[taps.length - 1] > 450) taps = [];
  taps.push(n);
  while (n - taps[0] > 1000) taps.shift();
  if (taps.length < 3) return false;
  taps = []; return true;
}

function style(def) {
  const dark = THEME === 'dark', st = DOC.createElement('style');
  st.textContent = `
  html, body { margin: 0; height: 100%; overflow: hidden; background: ${FRAMED && !REC ? 'transparent' : (def.bg && def.bg[THEME]) || (dark ? '#000' : '#fff')}; }
  body { -webkit-tap-highlight-color: transparent; -webkit-user-select: none; user-select: none; -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; }
  #di { position: fixed; inset: 0; overflow: hidden; will-change: opacity; touch-action: manipulation; }
  #di canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
  #di-ov { position: absolute; inset: 0; pointer-events: none; overflow: hidden; }
  #di-ov .tx { position: absolute; left: 0; top: 0; white-space: nowrap; opacity: 0; visibility: hidden; will-change: transform, opacity; }
  #di-ov .dc { display: inline-block; overflow: hidden; vertical-align: top; }
  #di-ov .ds { display: block; white-space: pre; will-change: transform; }
  .di-btn { position: fixed; left: 50%; bottom: calc(env(safe-area-inset-bottom, 0px) + ${22 + (S.safe ? S.safe.bottom : 0)}px); transform: translateX(-50%);
    min-width: 88px; min-height: 44px; padding: 0 22px; border-radius: 22px; font: 500 15px/42px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    letter-spacing: .01em; cursor: pointer; z-index: 5; transition: opacity .25s ease-out;
    ${dark ? 'border: 1px solid rgba(255,255,255,.24); background: rgba(14,14,16,.8); color: #f4f2f8;'
      : 'border: 1px solid rgba(20,18,30,.14); background: rgba(255,255,255,.92); color: #15111c; box-shadow: 0 2px 12px rgba(20,18,30,.08);'} }
  .di-btn:focus-visible { outline: 2px solid currentColor; outline-offset: 3px; }
  .di-btn[hidden] { display: none; }
  html.di-rec .di-btn { display: none; }`;
  DOC.head.appendChild(st);
}

/** the page's own background (colour + image, e.g. a fixed glow) so the frame's last picture IS the page */
function pageBg(root, def) {
  let col = (def.bg && def.bg[THEME]) || (THEME === 'dark' ? '#000' : '#fff'), img = 'none', att = 'scroll';
  try {
    const cs = P && P.getComputedStyle(P.document.body);
    if (cs) { const c = rgba(cs.backgroundColor); if (c && c[3] > 0.99) col = cs.backgroundColor; img = cs.backgroundImage || 'none'; att = cs.backgroundAttachment || 'scroll'; }
  } catch (e) { /* */ }
  root.style.backgroundColor = col;
  if (img && img !== 'none') { root.style.backgroundImage = img; root.style.backgroundAttachment = att; }
}

function resize() {
  const w = Math.max(1, W.innerWidth), h = Math.max(1, W.innerHeight);
  const r = REC ? Math.min(2, RATIO()) : Math.min(RATIO(), TIER_DPR[S.tier] || 1);
  const cw = Math.max(1, Math.round(w * r)), ch = Math.max(1, Math.round(h * r));
  S.w = w; S.h = h; S.dpr = cw / w;
  if (S.cv.width !== cw || S.cv.height !== ch) { S.cv.width = cw; S.cv.height = ch; S.held = false; }   // a new size clears the canvas: draw again
}

/** one picture at t. live (the playing loop): from the scene's still time on, the canvas keeps its last picture (no clear, no draw) */
function render(t, live) {
  const gl = S.G.gl, fin = !!live && t >= S.still;
  S.hold = fin && S.held;
  if (!S.hold) { gl.viewport(0, 0, S.cv.width, S.cv.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); }
  S.sc.frame(t);
  S.hold = false; if (fin) S.held = true;
  /* the hand-off: the whole frame dissolves into the page (its last picture is the page's own panel in place) */
  const o = 1 - H.eio(H.k(t, S.dur - OUT, S.dur));
  if (o !== S.lo) { S.lo = o; S.root.style.opacity = o >= 1 ? '' : o.toFixed(3); }
}

/* ------------------------------------------------------------------ warm-up + tier (perf, 12-18)
   Before the clock starts: every program runs and every buffer fills (render the busy moment and the first picture, GPU sync). Then the
   busy moment is drawn once more, timed with a GPU sync, and picks the tier once: <= 12 ms full, <= 30 ms lite (dpr 1.5), slower lite 2. */
const PX1 = new Uint8Array(4);
function gsync() { const gl = S.G.gl; gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, PX1); }
function warm() {
  render(S.busy); render(0); gsync();
  if (S.tier >= 2 || Q.has('tier')) return;
  const a = performance.now(); render(S.busy); gsync(); const ms = performance.now() - a;
  S.warmMs = Math.round(ms * 10) / 10;
  const k = ms <= 12 ? 0 : ms <= 30 ? 1 : 2;
  if (k > S.tier) { S.tier = k; resize(); }
  render(0); gsync();                                                     // the first picture, at the tier's size
}

function cleanup() {
  try { if (S.sc && S.sc.dispose) S.sc.dispose(); } catch (e) { /* */ }
  try { if (S.g) S.g.dispose(); } catch (e) { /* */ }
  try { const x = S.G && S.G.gl.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); } catch (e) { /* */ }
}

function done(why) {
  if (finished) return; finished = true;
  try { DOC.documentElement.setAttribute('data-intro-end', why); } catch (e) { /* */ }
  say('intro-done');
  if (FRAMED) { setTimeout(cleanup, 600); return; }
  const again = DOC.getElementById('di-again');   // standalone: Play again
  if (again && !REC && S.sc) { again.hidden = false; again.focus({ preventScroll: true }); }
}

export async function run(def) {
  const id = def.id, t00 = performance.now();
  S.safe = page.safe(); style(def);
  say = (m) => { if (FRAMED) try { W.parent.postMessage(m === 'intro-done' ? { dr: m, id } : { dr: m }, location.origin); } catch (e) { /* */ } };
  const root = DOC.createElement('div'); root.id = 'di'; root.setAttribute('aria-hidden', 'true'); root.style.visibility = 'hidden';
  root.innerHTML = '<canvas></canvas><div id="di-ov"></div>';
  pageBg(root, def);
  DOC.body.appendChild(root); S.root = root; S.cv = root.firstChild;
  const again = DOC.createElement('button'); again.type = 'button'; again.className = 'di-btn'; again.id = 'di-again'; again.textContent = 'Play again'; again.hidden = true;
  DOC.body.append(again);
  if (REC) DOC.documentElement.classList.add('di-rec');

  const rm = W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (rm && !REC) { root.style.display = 'none'; done('reduced motion'); return; }
  const safety = REC ? 0 : setTimeout(() => { if (!S.t0) done('no first frame'); }, 3000);
  try { S.G = mkGL(S.cv); } catch (e) { S.G = null; }
  if (!S.G) { console.warn('intro: no WebGL'); done('no webgl'); return; }
  S.cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); done('context lost'); });
  try { if (!Q.has('tier') && P && P.OlyPerf && P.OlyPerf.tier === 'lite') S.tier = 1; } catch (e) { /* */ }   // the page already runs lite
  resize();
  try { S.g = mkBatch(S.G, 512); } catch (e) { console.warn(e); done('no webgl'); return; }
  const ctx = {
    H, THEME, REC, P, page, safe: S.safe, g: S.g, ov: mkOv(root.lastChild),
    get w() { return S.w; }, get h() { return S.h; }, get dpr() { return S.dpr; }, get lite() { return S.lite; },
    field: (vs, fs, attrs, n) => mkField(S.G, vs, fs, attrs, n),
    left: () => Math.max(0, t00 + 1200 - performance.now()),
    waitFor,
  };
  let data = null;
  try { data = await def.load(ctx); } catch (e) { console.warn('intro: data', e); data = null; }
  if (finished) return;
  if (!data) { done('no data'); return; }
  try { S.sc = def.build(ctx, data); } catch (e) { console.error('intro: build failed', e); done('build'); return; }
  if (!S.sc || finished) { done('nothing to show'); return; }
  S.dur = S.sc.dur || def.dur; S.still = S.sc.still > 0 ? S.sc.still : Infinity; S.busy = S.sc.busy > 0 ? Math.min(S.sc.busy, S.dur) : S.dur * 0.3;
  /* warm up while hidden (every program, every buffer), time the busy frame, pick the tier; the first picture is t = 0 */
  try { if (REC) { render(S.busy); render(0); gsync(); } else warm(); } catch (e) { console.warn(e); done('warm-up'); return; }
  W.addEventListener('resize', resize);

  if (REC) { W.F = (t) => render(t); root.style.visibility = ''; render(0); W.READY = true; return; }

  const finish = (fast) => {
    if (finished) return;
    if (fast) { root.style.transition = 'opacity .25s ease-out'; root.style.opacity = '0'; setTimeout(() => done('skip'), 260); } else done('end');
  };
  const onSkip = (e) => { if (e && e.cancelable) e.preventDefault(); if (S.t0) S.t0 = -1; finish(true); };
  root.addEventListener('pointerdown', (e) => { if (tap3(e)) onSkip(e); });   // three quick taps; one or two do nothing
  DOC.addEventListener('keydown', (e) => { if (e.key === 'Escape' || e.key === ' ' || e.key === 'Enter') { if (!finished && DOC.activeElement !== again) onSkip(e); } });
  again.addEventListener('click', () => {
    finished = false; again.hidden = true; taps = []; root.style.transition = 'none'; root.style.opacity = '1'; S.lo = -1; S.t0 = 0; S.frames = 0; S.held = false; lastNow = 0;
    requestAnimationFrame(loop);
  });

  let lastNow = 0, nd = 0, judged = S.tier >= 2 || Q.has('tier');
  const dts = new Float64Array(64);
  function loop(now) {
    if (finished || S.t0 < 0) return;
    /* the clock starts NOW (performance.now), not at this frame's rAF time stamp: after a long task that stamp is the frame's begin
       time from before it, and the film would jump ahead by the task's length on its second frame */
    if (!S.t0) {
      S.t0 = performance.now(); if (safety) clearTimeout(safety); root.style.visibility = '';
      W.__intro = { t0: S.t0, tier: S.tier, warmMs: S.warmMs }; say('intro-start');
    }
    const t = Math.max(0, (now - S.t0) / 1000);
    /* the safety net while it plays: a median frame over 40 ms (under 25 fps) between 0.2 s and 1.2 s -> one tier down, once (a lighter
       canvas; text stays crisp: DOM). A steady 30 fps screen (33 ms: Low Power Mode) keeps its tier: fewer pixels would only be softer */
    if (!judged && lastNow && t > 0.2) {
      dts[nd++] = now - lastNow;
      if (nd >= 16 || t > 1.2) {
        judged = true; const a = dts.subarray(0, nd).sort();
        if (a[nd >> 1] > 40 && S.tier < 2) { S.tier++; resize(); W.__intro.tier = S.tier; }
      }
    }
    S.frames++; lastNow = now;
    render(t, true);
    if (t >= S.dur) { finish(false); return; }
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
}
