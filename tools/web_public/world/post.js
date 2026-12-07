// OLYMPUS HQ post (day-olyworld 2026-12-07): the cheap cinematic finish for the 'full' tier. The scene renders into one target (HDR half
// float when the phone can, 4x MSAA on WebGL2), a soft-threshold bright pass at 1/4 size, two blur levels (1/4 and 1/8, 5-tap linear
// gaussians), then ONE full-screen pass: scene + bloom, ACES film curve, a cold grade, vignette, a whisper of grain. ~7 small draws.
// 'lite' never builds this (direct render, no bloom).
import * as THREE from '../jarvis/three.module.min.js';

const VS = /* glsl */`varying vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

export function makePost(renderer, opts) {
  const o = opts || {}, gl = renderer.getContext(), ext = renderer.extensions;
  const isGL2 = renderer.capabilities.isWebGL2;
  const half = isGL2 ? (ext.has('EXT_color_buffer_float') || ext.has('EXT_color_buffer_half_float')) : (ext.has('OES_texture_half_float') && ext.has('EXT_color_buffer_half_float'));
  const type = half ? THREE.HalfFloatType : THREE.UnsignedByteType;
  const rt = (w, h, samples) => {
    const t = new THREE.WebGLRenderTarget(w, h, { type, depthBuffer: !!samples || samples === 0, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    if (samples && isGL2) t.samples = samples;
    return t;
  };
  let W = 2, H = 2;
  const scene = rt(W, H, o.samples == null ? 4 : o.samples);
  scene.depthBuffer = true;
  const A = rt(2, 2), B = rt(2, 2), C = rt(2, 2), D = rt(2, 2);
  const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
  const quad = new THREE.Mesh(tri, null); quad.frustumCulled = false;
  const fs = new THREE.Scene(); fs.add(quad);
  const mat = (frag, uniforms) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: frag, uniforms, depthTest: false, depthWrite: false, toneMapped: false });
  const bright = mat(/* glsl */`
    uniform sampler2D tSrc; uniform vec2 uTexel; uniform float uThr; varying vec2 vUv;
    vec3 tap(vec2 o) { return texture2D(tSrc, vUv + o * uTexel).rgb; }
    void main() {
      vec3 c = (tap(vec2(-1.0, -1.0)) + tap(vec2(1.0, -1.0)) + tap(vec2(-1.0, 1.0)) + tap(vec2(1.0, 1.0))) * 0.25;
      float l = max(c.r, max(c.g, c.b));
      gl_FragColor = vec4(c * smoothstep(uThr, uThr + 0.7, l), 1.0);
    }`, { tSrc: { value: null }, uTexel: { value: new THREE.Vector2() }, uThr: { value: half ? 0.85 : 0.6 } });
  const blur = mat(/* glsl */`
    uniform sampler2D tSrc; uniform vec2 uDir; varying vec2 vUv;
    void main() {
      vec3 c = texture2D(tSrc, vUv).rgb * 0.2270270270;
      c += (texture2D(tSrc, vUv + uDir * 1.3846153846).rgb + texture2D(tSrc, vUv - uDir * 1.3846153846).rgb) * 0.3162162162;
      c += (texture2D(tSrc, vUv + uDir * 3.2307692308).rgb + texture2D(tSrc, vUv - uDir * 3.2307692308).rgb) * 0.0702702703;
      gl_FragColor = vec4(c, 1.0);
    }`, { tSrc: { value: null }, uDir: { value: new THREE.Vector2() } });
  const copyDown = mat(/* glsl */`uniform sampler2D tSrc; uniform vec2 uTexel; varying vec2 vUv;
    void main() { vec3 c = texture2D(tSrc, vUv + uTexel * vec2(-0.5)).rgb + texture2D(tSrc, vUv + uTexel * vec2(0.5)).rgb + texture2D(tSrc, vUv + uTexel * vec2(0.5, -0.5)).rgb + texture2D(tSrc, vUv + uTexel * vec2(-0.5, 0.5)).rgb; gl_FragColor = vec4(c * 0.25, 1.0); }`,
  { tSrc: { value: null }, uTexel: { value: new THREE.Vector2() } });
  const comp = mat(/* glsl */`
    uniform sampler2D tScene; uniform sampler2D tB1; uniform sampler2D tB2; uniform float uB1; uniform float uB2; uniform float uExp; uniform float uTime; uniform float uFade; uniform vec2 uRes;
    varying vec2 vUv;
    vec3 aces(vec3 x) { const float a = 2.51, b = 0.03, c = 2.43, d = 0.59, e = 0.14; return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0); }
    vec3 toSRGB(vec3 c) { return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
    float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
    void main() {
      vec3 c = texture2D(tScene, vUv).rgb;
      vec3 b = texture2D(tB1, vUv).rgb * uB1 + texture2D(tB2, vUv).rgb * uB2;
      c = c + b;
      c = aces(c * uExp);
      float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
      c = mix(c, c * vec3(0.86, 0.96, 1.12), (1.0 - smoothstep(0.0, 0.45, l)) * 0.55);        // cold shadows
      c = mix(vec3(l), c, 1.08);                                                                // a touch more colour
      vec2 q = vUv - 0.5; q.x *= uRes.x / uRes.y;
      c *= 1.0 - smoothstep(0.35, 1.05, length(q)) * 0.55;                                      // vignette
      c = toSRGB(c);
      c += (hash(vUv * uRes + fract(uTime) * 91.0) - 0.5) * 0.018;                              // grain
      gl_FragColor = vec4(c * uFade, 1.0);
    }`, { tScene: { value: null }, tB1: { value: null }, tB2: { value: null }, uB1: { value: 0.95 }, uB2: { value: 0.85 }, uExp: { value: 1.0 }, uTime: { value: 0 }, uFade: { value: 1 }, uRes: { value: new THREE.Vector2(1, 1) } });

  function pass(m, target) { quad.material = m; renderer.setRenderTarget(target); renderer.render(fs, cam); }
  const api = {
    comp, half, bloom: true, b1: 0.95, b2: 0.85,
    setSize(w, h) {
      W = Math.max(2, w | 0); H = Math.max(2, h | 0);
      scene.setSize(W, H);
      const w4 = Math.max(2, W >> 2), h4 = Math.max(2, H >> 2), w8 = Math.max(2, W >> 3), h8 = Math.max(2, H >> 3);
      A.setSize(w4, h4); B.setSize(w4, h4); C.setSize(w8, h8); D.setSize(w8, h8);
      comp.uniforms.uRes.value.set(W, H);
    },
    render(world, camera, t) {
      renderer.setRenderTarget(scene); renderer.render(world, camera);
      if (api.bloom === false) { comp.uniforms.tScene.value = scene.texture; comp.uniforms.uB1.value = 0; comp.uniforms.uB2.value = 0; comp.uniforms.uTime.value = t || 0; pass(comp, null); return; }
      comp.uniforms.uB1.value = api.b1; comp.uniforms.uB2.value = api.b2;
      bright.uniforms.tSrc.value = scene.texture; bright.uniforms.uTexel.value.set(1 / W, 1 / H); pass(bright, A);
      blur.uniforms.tSrc.value = A.texture; blur.uniforms.uDir.value.set(1 / A.width, 0); pass(blur, B);
      blur.uniforms.tSrc.value = B.texture; blur.uniforms.uDir.value.set(0, 1 / A.height); pass(blur, A);
      copyDown.uniforms.tSrc.value = A.texture; copyDown.uniforms.uTexel.value.set(1 / A.width, 1 / A.height); pass(copyDown, C);
      blur.uniforms.tSrc.value = C.texture; blur.uniforms.uDir.value.set(1.5 / C.width, 0); pass(blur, D);
      blur.uniforms.tSrc.value = D.texture; blur.uniforms.uDir.value.set(0, 1.5 / C.height); pass(blur, C);
      comp.uniforms.tScene.value = scene.texture; comp.uniforms.tB1.value = A.texture; comp.uniforms.tB2.value = C.texture; comp.uniforms.uTime.value = t || 0;
      pass(comp, null);
    },
    dispose() { [scene, A, B, C, D].forEach((r) => r.dispose()); [bright, blur, copyDown, comp].forEach((m) => m.dispose()); tri.dispose(); },
  };
  return api;
}
