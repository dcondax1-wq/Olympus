// Colours of a made website: mixing, contrast, a dark twin of every palette. All plain hex in, hex out.
const hex = (c) => { const s = String(c).replace('#', ''), f = s.length === 3 ? s.replace(/./g, '$&$&') : s.slice(0, 6); return [0, 2, 4].map((i) => parseInt(f.slice(i, i + 2), 16) || 0); }, out = (a) => '#' + a.map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
export const mix = (a, b, t) => { const x = hex(a), y = hex(b); return out(x.map((v, i) => v + (y[i] - v) * t)); };
export const lum = (c) => { const [r, g, b] = hex(c).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
export const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
export const on = (bg, dark = '#14161a', light = '#ffffff') => (ratio(bg, light) >= 4.4 || ratio(bg, light) >= ratio(bg, dark) ? light : dark);
/** c moved away from bg until it can be read on it */
export function readable(c, bg, need = 4.6) { let x = c; const to = lum(bg) > 0.35 ? '#000000' : '#ffffff'; for (let i = 0; i < 12 && ratio(x, bg) < need; i++) x = mix(x, to, 0.14); return x; }
const hsl = (c) => { const [r, g, b] = hex(c).map((v) => v / 255), M = Math.max(r, g, b), m = Math.min(r, g, b), d = M - m, l = (M + m) / 2; let h = 0; if (d) h = M === r ? ((g - b) / d) % 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4; return [(h * 60 + 360) % 360, d ? d / (1 - Math.abs(2 * l - 1)) : 0, l]; };
const rgb = (h, s, l) => { const k = (n) => (n + h / 30) % 12, a = s * Math.min(l, 1 - l), f = (n) => l - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1))); return out([f(0), f(8), f(4)].map((v) => v * 255)); };
/** same colour, another hue: how strong and how light it is stays */
export const turn = (c, to) => { const [, s, l] = hsl(c), [h2, s2] = hsl(to); return s < 0.06 ? c : rgb(h2, Math.min(1, s * 0.55 + s2 * 0.45), l); };
export const warm = (c, t) => mix(c, t > 0 ? '#ff8a3c' : '#3c8aff', Math.abs(t));

export const NAMED = { red: '#c4281f', crimson: '#a8102f', orange: '#d9541e', coral: '#e8604c', peach: '#f3a98c', yellow: '#f2c230', gold: '#c79a2b', green: '#1f7a45', lime: '#9ccf2f', olive: '#66702a', sage: '#7f9a80', forest: '#1d4a30', mint: '#67c7a3', teal: '#0d6f73', turquoise: '#1aa6a6', cyan: '#1597b8', blue: '#1f4fc4', navy: '#1b2a5c', sky: '#3f95dd', indigo: '#4338a8', purple: '#6a3bb0', violet: '#7a4df0', lavender: '#9b86d8', pink: '#d2387c', magenta: '#b81f7e', rose: '#cf4a66', burgundy: '#6d1830', brown: '#6b3f22', tan: '#b48a5c', beige: '#cbb592', sand: '#cdb188', cream: '#efe4cf', black: '#15171a', charcoal: '#2b2f36', gray: '#6a7078', grey: '#6a7078', silver: '#a9afb6', white: '#ffffff' };

/** P = { paper, ink, tint, deep, dink, ac, on } -> the same look at night: deep grounds, light words, the accent lifted until it can be read */
export function night(P) {
  if (lum(P.paper) < 0.12) return P; const base = lum(P.deep) < 0.09 ? P.deep : mix(P.ink, '#000000', 0.35), paper = mix(base, '#050507', 0.55), ac = readable(lum(P.ac) < 0.1 ? mix(P.ac, P.tint, 0.72) : P.ac, paper, 4.6);
  return { ...P, paper, ink: mix(P.tint, '#ffffff', 0.62), tint: mix(base, '#0a0a0d', 0.2), deep: mix(base, P.ac, 0.22), dink: '#ffffff', ac, on: on(ac) };
}
/** n steps darker (1 = the night look, 2 = deeper still) or, negative, lighter, without losing the words */
export function shade(P, n) {
  if (!n) return P; if (n > 0) { const N = night(P); return n > 1 || N === P ? { ...N, paper: mix(N.paper, '#000000', 0.55), tint: mix(N.tint, '#000000', 0.45), deep: mix(N.deep, '#000000', 0.35) } : N; }
  if (n < 0 && lum(P.paper) < 0.12) { const paper = mix(P.ink, '#ffffff', 0.72), ink = mix(P.paper, '#000000', 0.1), ac = readable(P.ac, paper, 4.6); return { ...P, paper, ink, tint: mix(paper, P.ac, 0.1), ac, on: on(ac) }; }
  const t = 0.5 * Math.min(2, -n), paper = mix(P.paper, '#ffffff', t), tint = mix(P.tint, '#ffffff', t); return { ...P, paper, tint, ac: readable(P.ac, tint, 4.5) };
}
/** "make it blue", "navy and orange": the whole palette follows, not only the buttons */
export function paint(P, a, b) {
  const plain = /^(?:white|cream|beige|ivory|black|charcoal|gr[ae]y|silver)$/; if (b && plain.test(b) && !plain.test(a)) b = ''; else if (b && plain.test(a) && !plain.test(b)) [a, b] = [b, '']; const A = NAMED[a] || a, B = b ? NAMED[b] || b : '', gray = (c) => hsl(c)[1] < 0.1, dark = lum(P.paper) < 0.12;
  if (dark) { const ac = readable(B || A, P.paper, 4.6); return { ...P, paper: gray(A) ? P.paper : mix(mix(A, '#000000', 0.86), P.paper, 0.3), tint: gray(A) ? P.tint : mix(A, '#000000', 0.78), deep: lum(A) > 0.4 ? mix(A, '#000000', 0.45) : A, dink: '#ffffff', ac, on: on(ac) }; }
  const strong = lum(A) > 0.42 ? mix(A, '#000000', 0.42) : A, ac = readable(B || strong, '#ffffff', 4.6), paper = /^(?:white|black|charcoal|gr[ae]y|silver)$/.test(a) ? '#ffffff' : mix(A, '#ffffff', 0.965), deep = lum(A) > 0.1 ? mix(A, '#05070c', 0.62) : mix(A, '#05070c', 0.15);
  return { ...P, paper, tint: a === 'white' ? '#f4f5f6' : mix(A, '#ffffff', lum(A) > 0.5 ? 0.62 : 0.87), ink: mix(deep, '#000000', 0.35), deep, dink: mix(A, '#ffffff', 0.9), ac, on: on(ac) };
}
