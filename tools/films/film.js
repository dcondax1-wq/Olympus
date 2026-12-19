// Olympus intro films (12-16): shared engine. Deterministic: window.F(t) draws the frame at t seconds; rec.js grabs 60 fps.
// Look: black, neon purple #af4bf1 (was gold until owner 12-19 'no gold anywhere'), mint #77db89, neon pink #ff3d9a, cyan #3de1ff; no serif.
import * as THREE from './three.module.min.js';
export { THREE };
// ?h=2352: a taller frame of the same width (owner 12-18 'the sizing is wrong': iPhone 16 Pro = 402 x 874 = 1080 x 2348; a 1080 x 1920
// film cover-cropped there lost 9 % at each side and cut the OLYMPUS logo). The camera keeps the same SIDE framing (taller view, nothing cut).
const _H = +new URLSearchParams(location.search).get('h');
export const W = 1080, H = _H >= 1920 && _H <= 2608 ? Math.round(_H / 16) * 16 : 1920;
export const C = { violet: new THREE.Color('#af4bf1'), mint: new THREE.Color('#77db89'), pink: new THREE.Color('#ff3d9a'), cyan: new THREE.Color('#3de1ff'), white: new THREE.Color('#ffffff') };

export function rng(seed) {
  return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const seg = (t, a, b) => clamp((t - a) / (b - a));
export const mix = (a, b, k) => a + (b - a) * k;
export const ease = {
  inOut: (t) => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2,
  out: (t) => 1 - Math.pow(1 - t, 3),
  in: (t) => t * t * t,
  expo: (t) => t >= 1 ? 1 : 1 - Math.pow(2, -10 * t),
  back: (t) => { const c = 1.70158; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); },
};

export async function nq() { return (await fetch('nq.json')).json(); }

// Glow points: per-point position / colour / size, additive. fade: far points dim (fog).
export function glowPoints(n, opts = {}) {
  const g = new THREE.BufferGeometry();
  const pos = new Float32Array(n * 3), col = new Float32Array(n * 3), size = new Float32Array(n);
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('acol', new THREE.BufferAttribute(col, 3));
  g.setAttribute('asize', new THREE.BufferAttribute(size, 1));
  const m = new THREE.ShaderMaterial({
    uniforms: { scale: { value: H * 0.5 }, fogNear: { value: opts.fogNear || 1e5 }, fogFar: { value: opts.fogFar || 2e5 }, core: { value: opts.core ?? 0.35 } },
    vertexShader: `attribute vec3 acol; attribute float asize; varying vec3 vC; varying float vF;
      uniform float scale, fogNear, fogFar;
      void main(){ vC = acol; vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vF = 1.0 - smoothstep(fogNear, fogFar, -mv.z);
        gl_PointSize = clamp(asize * scale / max(0.1, -mv.z), 0.0, 256.0); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying vec3 vC; varying float vF; uniform float core;
      void main(){ vec2 p = gl_PointCoord - 0.5; float d = length(p) * 2.0; if (d > 1.0) discard;
        float a = exp(-d * d * 5.0) + core * exp(-d * d * 60.0); gl_FragColor = vec4(vC * a * vF, 1.0); }`,
    transparent: true, depthWrite: false, depthTest: opts.depthTest ?? false, blending: THREE.AdditiveBlending,
  });
  const p = new THREE.Points(g, m);
  p.frustumCulled = false;
  p.set = (i, x, y, z, c, k, s) => { pos[i * 3] = x; pos[i * 3 + 1] = y; pos[i * 3 + 2] = z; col[i * 3] = c.r * k; col[i * 3 + 1] = c.g * k; col[i * 3 + 2] = c.b * k; size[i] = s; };
  p.done = () => { g.attributes.position.needsUpdate = true; g.attributes.acol.needsUpdate = true; g.attributes.asize.needsUpdate = true; };
  return p;
}

// Additive line segments with per-vertex colour (crisp 1 px threads that the bloom turns into light).
export function glowLines(nSeg, opts = {}) {
  const g = new THREE.BufferGeometry();
  const pos = new Float32Array(nSeg * 6), col = new Float32Array(nSeg * 6);
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  const m = new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, fog: !!opts.fog });
  const l = new THREE.LineSegments(g, m);
  l.frustumCulled = false;
  l.set = (i, a, b, ca, ka, cb, kb) => {
    pos.set([a.x, a.y, a.z, b.x, b.y, b.z], i * 6);
    col.set([ca.r * ka, ca.g * ka, ca.b * ka, cb.r * kb, cb.g * kb, cb.b * kb], i * 6);
  };
  l.done = () => { g.attributes.position.needsUpdate = true; g.attributes.color.needsUpdate = true; };
  return l;
}

// Renderer + bloom + vignette + grain. post(t, {bloom, flash, vig}) renders the scene through it.
export function stage(canvas, fov = 42) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  r.setPixelRatio(1); r.setSize(W, H, false); r.setClearColor(0x000000, 1);
  canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
  r.outputColorSpace = THREE.LinearSRGBColorSpace;
  const scene = new THREE.Scene();
  const cam = new THREE.PerspectiveCamera(H === 1920 ? fov : 2 * Math.atan(Math.tan(fov * Math.PI / 360) * H / 1920) * 180 / Math.PI, W / H, 0.1, 2000);
  const rt = (w, h, s = 0) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: s });
  const full = rt(W, H, 4), a = rt(W / 4, H / 4), b = rt(W / 4, H / 4), a2 = rt(W / 8, H / 8), b2 = rt(W / 8, H / 8), s1 = rt(W / 8, H / 16), s2 = rt(W / 8, H / 16);
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
  const qs = new THREE.Scene(); qs.add(quad); const qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const vs = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
  const bright = new THREE.ShaderMaterial({ uniforms: { src: { value: null } }, vertexShader: vs,
    fragmentShader: `uniform sampler2D src; varying vec2 vUv; void main(){ vec3 c = texture2D(src, vUv).rgb; float l = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(c * smoothstep(0.12, 0.9, l), 1.0); }` });
  const blur = new THREE.ShaderMaterial({ uniforms: { src: { value: null }, dir: { value: new THREE.Vector2() } }, vertexShader: vs,
    fragmentShader: `uniform sampler2D src; uniform vec2 dir; varying vec2 vUv;
      void main(){ vec3 c = texture2D(src, vUv).rgb * 0.2270;
        c += (texture2D(src, vUv + dir * 1.3846).rgb + texture2D(src, vUv - dir * 1.3846).rgb) * 0.3162;
        c += (texture2D(src, vUv + dir * 3.2308).rgb + texture2D(src, vUv - dir * 3.2308).rgb) * 0.0703;
        gl_FragColor = vec4(c, 1.0); }` });
  const comp = new THREE.ShaderMaterial({ uniforms: { src: { value: null }, b1: { value: null }, b2: { value: null }, sk: { value: null }, streak: { value: 0.6 }, bloom: { value: 1.2 }, flash: { value: 0 }, vig: { value: 1 }, seed: { value: 0 }, ca: { value: 0.0015 }, fc: { value: new THREE.Vector2(0.5, 0.5) } },
    vertexShader: vs,
    fragmentShader: `uniform sampler2D src, b1, b2, sk; uniform float bloom, flash, vig, seed, ca, streak; uniform vec2 fc; varying vec2 vUv;
      float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233)) + seed) * 43758.5453); }
      void main(){ vec2 d = (vUv - 0.5); float r2 = dot(d, d);
        vec3 c = vec3(texture2D(src, vUv + d * ca * 4.0).r, texture2D(src, vUv).g, texture2D(src, vUv - d * ca * 4.0).b);
        c += (texture2D(b1, vUv).rgb * 0.9 + texture2D(b2, vUv).rgb * 1.4) * bloom;
        c += texture2D(sk, vUv).rgb * streak * vec3(0.55, 0.8, 1.15);   // anamorphic streak (cinema lens)
        c = c / (1.0 + c * 0.18);                                   // soft shoulder: hot cores stay white, no clipping bands
        c *= mix(1.0, smoothstep(0.62, 0.05, r2 * 1.6), vig);       // vignette
        vec2 da = (vUv - fc) * vec2(1.0, ${(H / W).toFixed(4)}); float ra = dot(da, da);    // aspect-true distance (round burst on a tall frame)
        c += flash * vec3(1.0, 0.93, 0.8) * (exp(-ra * 60.0) * 1.6 + exp(-ra * 8.0) * 0.25);   // flash core + soft bloom
        c += flash * vec3(0.75, 0.9, 1.0) * exp(-da.y * da.y * 2500.0) * exp(-da.x * da.x * 1.5) * 1.2;  // horizontal lens line
        c += (h(vUv * 1000.0) - 0.5) * 0.045;                        // film grain
        gl_FragColor = vec4(c, 1.0); }` });
  function pass(mat, target) { quad.material = mat; r.setRenderTarget(target); r.render(qs, qc); }
  function post(t, o = {}) {
    r.setRenderTarget(full); r.render(scene, cam);
    bright.uniforms.src.value = full.texture; pass(bright, a);
    for (let k = 0; k < 2; k++) {
      blur.uniforms.src.value = a.texture; blur.uniforms.dir.value.set(1 / (W / 4), 0); pass(blur, b);
      blur.uniforms.src.value = b.texture; blur.uniforms.dir.value.set(0, 1 / (H / 4)); pass(blur, a);
    }
    blur.uniforms.src.value = a.texture; blur.uniforms.dir.value.set(1 / (W / 8), 0); pass(blur, b2);
    blur.uniforms.src.value = b2.texture; blur.uniforms.dir.value.set(0, 1 / (H / 8)); pass(blur, a2);
    for (let k = 0; k < 2; k++) {
      blur.uniforms.src.value = a2.texture; blur.uniforms.dir.value.set(2 / (W / 8), 0); pass(blur, b2);
      blur.uniforms.src.value = b2.texture; blur.uniforms.dir.value.set(0, 2 / (H / 8)); pass(blur, a2);
    }
    blur.uniforms.src.value = a2.texture; blur.uniforms.dir.value.set(3 / (W / 8), 0); pass(blur, s1);
    blur.uniforms.src.value = s1.texture; blur.uniforms.dir.value.set(8 / (W / 8), 0); pass(blur, s2);
    blur.uniforms.src.value = s2.texture; blur.uniforms.dir.value.set(18 / (W / 8), 0); pass(blur, s1);
    comp.uniforms.sk.value = s1.texture; comp.uniforms.streak.value = o.streak ?? 0.6;
    comp.uniforms.src.value = full.texture; comp.uniforms.b1.value = a.texture; comp.uniforms.b2.value = a2.texture;
    comp.uniforms.bloom.value = o.bloom ?? 1.2; comp.uniforms.flash.value = o.flash ?? 0; comp.uniforms.vig.value = o.vig ?? 1;
    comp.uniforms.seed.value = Math.floor(t * 60) * 1.618; comp.uniforms.ca.value = o.ca ?? 0.0015; comp.uniforms.fc.value.set(...(o.fc || [0.5, 0.5]));
    pass(comp, null);
  }
  return { r, scene, cam, post };
}

// Title overlay (HTML, driven per frame: no CSS animation, so every frame is exact).
export function title(main = 'OLYMPUS', sub = 'NQ · TRADING HQ', accent = '#af4bf1') {
  const el = document.createElement('div');
  el.innerHTML = `<div class="tt"></div><div class="tb"></div><div class="ts"></div>`;
  Object.assign(el.style, { position: 'absolute', left: '0', right: '0', top: '0', bottom: '0', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', pointerEvents: 'none' });
  const tt = el.children[0], tb = el.children[1], ts = el.children[2];
  tt.textContent = main; ts.textContent = sub;
  Object.assign(tt.style, { font: '200 112px "Inter Display", Inter, sans-serif', color: '#fff', whiteSpace: 'nowrap', textShadow: `0 0 18px ${accent}, 0 0 60px ${accent}aa, 0 0 140px ${accent}66` });
  Object.assign(tb.style, { height: '3px', marginTop: '34px', background: `linear-gradient(90deg, transparent, ${accent}, #fff, ${accent}, transparent)`, boxShadow: `0 0 24px ${accent}` });
  Object.assign(ts.style, { font: '500 34px Inter, sans-serif', color: '#77db89', letterSpacing: '0.42em', marginTop: '30px', paddingLeft: '0.42em', textShadow: '0 0 16px #77db8999' });
  document.body.appendChild(el);
  return (k, y = 0) => {   // k 0..1 reveal
    const a = ease.out(seg(k, 0, 0.55)), b = ease.inOut(seg(k, 0.25, 0.9)), c = ease.out(seg(k, 0.5, 1));
    tt.style.opacity = a; tt.style.letterSpacing = mix(0.7, 0.34, ease.out(seg(k, 0, 1))) + 'em'; tt.style.paddingLeft = tt.style.letterSpacing;
    tt.style.filter = `blur(${mix(14, 0, a)}px)`; tt.style.transform = `translateY(${y}px) scale(${mix(1.12, 1, ease.out(seg(k, 0, 1)))})`;
    tb.style.width = mix(0, 560, b) + 'px'; tb.style.opacity = b; tb.style.transform = `translateY(${y}px)`;
    ts.style.opacity = c; ts.style.transform = `translateY(${y + mix(18, 0, c)}px)`;
  };
}

export function page(F) {
  document.body.style.cssText = `margin:0;background:#000;width:${W}px;height:${H}px;overflow:hidden;position:relative`;
  window.F = F; window.READY = true;
}
