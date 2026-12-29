/* New hubs of 12-28 (cash, smallacct, btcclock, metals): the few things they share. Text only ever goes in as text, never as markup. */
import { H, THREE } from './hubs.js?v=12';
const DOC = document;
export const phone = () => innerWidth < 900;
export const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
export const box = (k) => DOC.querySelector('[data-k="' + k + '"]');
/** the one sentence under the title. The shared oneLine() drops every text with a money word; these pages are about public prices, never his own. */
export function sentence(text) {
  const row = DOC.querySelector('.hub-card .hub-row'); let p = DOC.querySelector('.hub-one');
  if (!p) { p = el('p', 'hub-one'); row.after(p); }
  p.textContent = text; DOC.body.classList.add('has-one');
}
/** rows of [left, small text under it, right, tone, share 0..1 of the bar] */
export function rows(k, list) {
  const b = box(k); if (!b) return; b.textContent = '';
  for (const [a, sub, v, tone, w] of list) {
    const r = el('div', 'nh-r' + (tone ? ' is-' + tone : '')), l = el('span', '', a); if (sub) l.append(el('small', '', sub));
    r.append(l, el('b', '', v)); if (w != null) { const i = el('i'); i.style.setProperty('--w', (H.clamp(w, 0, 1) * 100).toFixed(1) + '%'); r.append(i); } b.append(r);
  }
}
/** outside links, only https, opened apart from the site */
export function links(node, list) {
  for (const s of list || []) { const u = typeof s === 'string' ? s : s && s.url; if (!/^https:\/\/[^\s"'<>]+$/.test(u || '')) continue;
    const a = el('a', 'nh-a', (s && s.name) || new URL(u).hostname.replace(/^www\./, '')); a.href = u; a.target = '_blank'; a.rel = 'noopener noreferrer nofollow'; node.append(a); }
}
/** a picture drawn with the 2D pen, as a sharp texture */
export function print(w, h, draw, r) {
  const c = DOC.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.anisotropy = r ? Math.min(8, r.capabilities.getMaxAnisotropy()) : 4; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t;
}
export const FONT = '"Inter", system-ui, -apple-system, "Segoe UI", sans-serif';
/** put a chunk of GLSL into a standard material: o = { uniforms, vdecl, vert, fdecl, color, rough, normal, glow } */
export function patch(m, o) {
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, o.uniforms || {});
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + (o.vdecl || '')).replace('#include <begin_vertex>', '#include <begin_vertex>\n' + (o.vert || ''));
    if (o.vnormal) s.vertexShader = s.vertexShader.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n' + o.vnormal);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + (o.fdecl || '')).replace('#include <color_fragment>', '#include <color_fragment>\n' + (o.color || ''))
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + (o.rough || '')).replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + (o.normal || ''))
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + (o.glow || ''));
  };
  m.customProgramCacheKey = () => o.key; return m;
}
/** a studio of your own soft boxes for things that face the viewer: boxes = [[colour, strength, x, y, z, width, height], ...] */
export function lightRoom(renderer, room, boxes) {
  const s = new THREE.Scene(), g = new THREE.BoxGeometry(1, 1, 1), bin = [g], put = (c, k, side) => { const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: side || THREE.FrontSide }); bin.push(m); return m; };
  const r = new THREE.Mesh(g, put(room, 1, THREE.BackSide)); r.scale.setScalar(40); s.add(r);
  for (const [c, k, x, y, z, w, h] of boxes) { const m = new THREE.Mesh(g, put(c, k)); m.position.set(x, y, z); m.scale.set(w, h, 0.2); m.lookAt(0, 0, 0); s.add(m); }
  const p = new THREE.PMREMGenerator(renderer), rt = p.fromScene(s, 0.03, 0.1, 60); p.dispose(); for (const b of bin) b.dispose(); return rt.texture;
}
export const day = (s) => H.md(s) + ', ' + s.slice(0, 4);
export const hour = (h) => (h % 12 || 12) + ' ' + (h < 12 ? 'AM' : 'PM');
export const sg = (v, d = 2, u = '%') => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(d) + u;
