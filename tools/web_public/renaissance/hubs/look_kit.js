/* Look kit (night-1228, lane looks-a): the few parts the rebuilt hubs share. Turned and cut metal (a lathe with crisp edges and an open
 * wedge, so you look inside), one key light that throws a real shadow, and small shader hooks. No data is read here, nothing is random. */
import * as THREE from '../../jarvis/three.module.min.js';

/** the tile picture (tools/hubs/posters_missing.mjs) is cut from the upper part of a page without its sheet: units to lower the view by, so the hero sits in the middle of it */
export const poster = (units) => (/[?&]poster=1/.test(location.search) ? units : 0);

/** a turned part. prof: closed or open list of [radius, y]; phi0..phi1 the part that is there (radians, 0 = toward +z).
 *  Every profile step keeps its own hard edge. aSide: 0 = turned skin, 1 = a cut face, 2 = a step whose index is in `inner`. */
export function turn(prof, seg, phi0 = 0, phi1 = Math.PI * 2, o = {}) {
  const P = [], N = [], S = [], I = [], full = phi1 - phi0 > Math.PI * 2 - 1e-4, inner = o.inner || [], n = prof.length, last = o.open ? n - 1 : n;
  for (let i = 0; i < last; i++) {
    const a = prof[i], b = prof[(i + 1) % n], dr = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dr, dy); if (l < 1e-6) continue;
    const nr = dy / l, ny = -dr / l, base = P.length / 3, side = inner.includes(i) ? 2 : 0;
    for (let k = 0; k <= seg; k++) { const f = phi0 + (phi1 - phi0) * k / seg, s = Math.sin(f), c = Math.cos(f); P.push(a[0] * s, a[1], a[0] * c, b[0] * s, b[1], b[0] * c); N.push(nr * s, ny, nr * c, nr * s, ny, nr * c); S.push(side, side); }
    for (let k = 0; k < seg; k++) { const q = base + k * 2; I.push(q, q + 2, q + 1, q + 1, q + 2, q + 3); }
  }
  if (!full && !o.open) {
    const T = THREE.ShapeUtils.triangulateShape(prof.map((p) => new THREE.Vector2(p[0], p[1])), []);
    for (const [f, sg] of [[phi0, -1], [phi1, 1]]) {
      const base = P.length / 3, s = Math.sin(f), c = Math.cos(f);
      for (const p of prof) { P.push(p[0] * s, p[1], p[0] * c); N.push(sg * c, 0, -sg * s); S.push(1); }
      for (const t of T) I.push(...(sg > 0 ? [base + t[0], base + t[1], base + t[2]] : [base + t[0], base + t[2], base + t[1]]));
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('aSide', new THREE.Float32BufferAttribute(S, 1)); g.setIndex(I);
  return g;
}

/** the key light with a real shadow. The map is drawn again only after call(): a still scene pays for it once. */
export function sun(renderer, scene, o = {}) {
  const l = new THREE.DirectionalLight(o.color ?? 0xffffff, o.k ?? 2.4), s = o.size || 60; l.position.set(...(o.from || [-60, 90, 70])); l.target.position.set(...(o.to || [0, 0, 0])); scene.add(l, l.target);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.shadowMap.autoUpdate = false; renderer.shadowMap.needsUpdate = true;
  l.castShadow = true; l.shadow.mapSize.set(o.map || 2048, o.map || 2048); l.shadow.bias = o.bias ?? -0.0006; l.shadow.normalBias = o.nb ?? 0.12; l.shadow.radius = o.soft ?? 3;
  const c = l.shadow.camera, d = l.position.distanceTo(l.target.position); c.left = -s; c.right = s; c.top = s; c.bottom = -s; c.near = Math.max(0.1, d - s * 1.8); c.far = d + s * 1.8; c.updateProjectionMatrix();
  return { light: l, call: () => { renderer.shadowMap.needsUpdate = true; } };
}

/** hang shader code on a standard material: { u: uniforms, vHead, vMain (after begin_vertex), fHead, fColor (after color), fRough (after roughness), fGlow (after emissive) } */
export function hook(m, h) {
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, h.u || {});
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + (h.vHead || '')).replace('#include <begin_vertex>', '#include <begin_vertex>\n' + (h.vMain || ''));
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + (h.fHead || ''))
      .replace('#include <color_fragment>', '#include <color_fragment>\n' + (h.fColor || '')).replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + (h.fRough || ''))
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + (h.fNormal || '')).replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + (h.fGlow || ''));
  };
  m.customProgramCacheKey = () => h.key || (h.vHead || '') + (h.vMain || '') + (h.fHead || '') + (h.fColor || '') + (h.fRough || '') + (h.fNormal || '') + (h.fGlow || '');
  return m;
}
/** cheap value noise for the hooks above (GLSL) */
export const NOISE3 = `float k1(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float k3(vec3 x){ vec3 i = floor(x), f = fract(x); f = f*f*(3.-2.*f); return mix(mix(mix(k1(i), k1(i+vec3(1,0,0)), f.x), mix(k1(i+vec3(0,1,0)), k1(i+vec3(1,1,0)), f.x), f.y), mix(mix(k1(i+vec3(0,0,1)), k1(i+vec3(1,0,1)), f.x), mix(k1(i+vec3(0,1,1)), k1(i+vec3(1,1,1)), f.x), f.y), f.z); }
`;

/** a box with rounded edges (one bevel step is enough for a highlight) */
export class RoundedBox extends THREE.ExtrudeGeometry {
  constructor(w, h, d, r = 0.2, n = 3) {
    const x = w / 2 - r, y = h / 2 - r, s = new THREE.Shape(); s.moveTo(-x, -y - r); s.lineTo(x, -y - r); s.absarc(x, -y, r, -Math.PI / 2, 0); s.lineTo(x + r, y); s.absarc(x, y, r, 0, Math.PI / 2); s.lineTo(-x, y + r); s.absarc(-x, y, r, Math.PI / 2, Math.PI); s.lineTo(-x - r, -y); s.absarc(-x, -y, r, Math.PI, Math.PI * 1.5);
    super(s, { depth: Math.max(0.01, d - 2 * r), bevelEnabled: true, bevelSize: r * .6, bevelOffset: -r * .6, bevelThickness: r, bevelSegments: n, curveSegments: n }); this.translate(0, 0, -(d - 2 * r) / 2);
  }
}
