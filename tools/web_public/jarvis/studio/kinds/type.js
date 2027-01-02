// WORDS AS SHAPES (PAPERS, 2027-01-02): a line of letters as svg paths, kerned. set('geo', 'Name', { size, track }) -> { g: '<path ...>', w, cap, h } standing on y = 0, from x = 0
import { TYPE } from './type-data.js';
const KERN = {}; const kern = (f) => KERN[f] || (KERN[f] = (() => { const M = {}; for (const part of TYPE[f].k.split(';')) { const a = part[0]; for (const m of part.slice(1).matchAll(/([+-]\d+)([A-Za-z]+)/g)) for (const b of m[2]) M[a + b] = +m[1]; } return M; })());
export const FACES = Object.keys(TYPE);
export const clear = (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[\u2018\u2019]/g, "'").replace(/[^A-Za-z0-9&'.\-+!,$/:?% ]/g, '');
const pct = (F) => { const C = F.cap, R = C * 0.25, q = C * 0.1, W = C * 1.12, o = (x, y) => `M${x - R} ${y}a${R} ${R} 0 1 1 ${2 * R} 0a${R} ${R} 0 1 1 ${-2 * R} 0zM${x - q} ${y}a${q} ${q} 0 1 0 ${2 * q} 0a${q} ${q} 0 1 0 ${-2 * q} 0z`; return [W, o(R + 6, -C + R) + o(W - R - 6, -R) + `M${W * 0.22} 0L${W * 0.64} ${-C}h${C * 0.15}L${W * 0.22 + C * 0.15} 0z`]; };
const each = (face, text, track) => { const F = TYPE[face], K = kern(face), L = [...clear(text)], out = []; let x = 0; L.forEach((c, i) => { if (c === ' ') { x += F.x * 0.68 + track; return; } const g = F.g[c] || (c === '%' ? pct(F) : F.g['-']); out.push({ c, x, a: g[0], d: g[1] }); x += g[0] + (K[c + L[i + 1]] || 0) + track; }); return { out, w: Math.max(0, x - track) }; };
const r = (n) => Math.round(n * 100) / 100;
export function set(face, text, o = {}) { const F = TYPE[face], k = (o.size || 100) / 500, t = (o.track || 0) * 500, { out, w } = each(face, text, t); return { desc: /[gjpqy,Q]/.test(text) ? F.cap * k * 0.34 : 0, g: out.map((l) => `<path transform="translate(${r(l.x * k)} 0) scale(${r(k * 1000) / 1000})" d="${l.d}"/>`).join(''), w: w * k, cap: F.cap * k, x: F.x * k, letters: out.map((l) => ({ c: l.c, x: l.x * k, w: l.a * k })) }; }
/** the size at which the line is exactly w wide */
export const fit = (face, text, w, o = {}) => { const one = set(face, text, { ...o, size: 100 }); return Math.min(o.max || 1e9, one.w ? 100 * w / one.w : 100); };
/** letters around a circle: top = middle of the line, up = feet toward the middle; under = reads along the bottom */
export function ring(face, text, R, size, o = {}) { const F = TYPE[face], k = size / 500, t = (o.track === undefined ? 0.08 : o.track) * 500, { out, w } = each(face, text, t), all = w * k / R, s = o.under ? -1 : 1, rad = o.under ? R + F.cap * k : R; return { ang: all, g: out.map((l) => { const a = ((l.x + l.a / 2) * k / R - all / 2) * s; return `<path transform="rotate(${r(a * 180 / Math.PI + (o.under ? 0 : 0))}) translate(${r(-l.a * k / 2)} ${r(o.under ? rad : -rad)}) scale(${r(k * 1000) / 1000})" d="${l.d}"/>`; }).join('') }; }
/** one line in the middle of x */
export const mid = (face, text, x, y, o) => { const t = set(face, text, o); return { ...t, g: `<g transform="translate(${r(x - t.w / 2)} ${r(y)})">${t.g}</g>` }; };
export const at = (face, text, x, y, o) => { const t = set(face, text, o); return { ...t, g: `<g transform="translate(${r(x)} ${r(y)})">${t.g}</g>` }; };
/** words into lines no wider than w at that size */
export function wrap(face, text, w, o = {}) { const W = clear(text).split(/\s+/).filter(Boolean), L = []; for (const x of W) { const last = L[L.length - 1]; if (last !== undefined && set(face, last + ' ' + x, o).w <= w) L[L.length - 1] = last + ' ' + x; else L.push(x); } return L; }
