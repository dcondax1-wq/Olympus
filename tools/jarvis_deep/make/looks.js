/* The look of a made thing as a handful of numbers (APPMAKE, 2027-01-02): colours, two typefaces, a scale, a corner. Claude chooses them; this file checks them (words can always be
 * read), writes them as CSS variables, and changes them by his words without a call: "darker", "make it blue", "bigger headline", "another font". Pure. */
const S = (x) => String(x == null ? '' : x);
/* typefaces that are on an iPhone and a Mac, with a near one for Windows: a made page has no network to fetch any */
export const FONTS = {
  grotesk: '"Avenir Next","Segoe UI Variable Display","Segoe UI",system-ui,sans-serif', neo: '"Helvetica Neue",Helvetica,Arial,sans-serif', condensed: '"Avenir Next Condensed","Bahnschrift SemiCondensed","Arial Narrow",sans-serif',
  din: '"DIN Alternate",Bahnschrift,"Arial Narrow",sans-serif', geometric: 'Futura,"Century Gothic",CenturyGothic,sans-serif', didone: 'Didot,"Bodoni 72","Bodoni MT","Playfair Display",Georgia,serif', oldstyle: '"Iowan Old Style","Palatino Nova",Palatino,"Palatino Linotype",serif',
  book: 'Charter,"Bitstream Charter","Sitka Text",Cambria,serif', slab: 'Rockwell,"Rockwell Nova","Roboto Slab",Georgia,serif', clarendon: 'Superclarendon,"Bookman Old Style",Georgia,serif', humanist: 'Optima,Candara,"Gill Sans",sans-serif', gill: '"Gill Sans","Gill Sans MT",Calibri,sans-serif',
  baskerville: 'Baskerville,"Baskerville Old Face","Hoefler Text",Garamond,serif', typewriter: '"American Typewriter","Courier Prime","Courier New",serif', mono: 'ui-monospace,"SF Mono",Menlo,Consolas,monospace', rounded: 'ui-rounded,"SF Pro Rounded","Arial Rounded MT Bold","Nunito",system-ui,sans-serif', hand: '"Bradley Hand","Segoe Print","Comic Sans MS",cursive', system: '-apple-system,system-ui,"Segoe UI",Roboto,sans-serif',
};
const PAIRS = [['grotesk', 'grotesk'], ['didone', 'neo'], ['slab', 'grotesk'], ['condensed', 'grotesk'], ['oldstyle', 'humanist'], ['geometric', 'book'], ['baskerville', 'gill'], ['din', 'neo'], ['clarendon', 'grotesk'], ['rounded', 'system']];
export const DEFAULT = { bg: '#f7f8f7', ink: '#14201f', soft: '#4c5b59', card: '#ffffff', line: '#d5dcda', accent: '#0f6b62', on: '#ffffff', dark: '#10211f', ondark: '#eef4f2', head: 'grotesk', body: 'grotesk', radius: 10, h: 1, t: 1 };

/* ---------------------------------------------------------------- colour */
const hex = (x) => { let s = S(x).trim().toLowerCase(); if (/^#[0-9a-f]{3}$/.test(s)) s = '#' + [...s.slice(1)].map((c) => c + c).join(''); return /^#[0-9a-f]{6}$/.test(s) ? s : ''; };
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), to = (r) => '#' + r.map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
export const lum = (h) => { const [r, g, b] = rgb(h).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
export const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
export const mix = (a, b, k) => { const x = rgb(a), y = rgb(b); return to(x.map((v, i) => v + (y[i] - v) * k)); };
/** pushed towards black or white until it can be read on the ground */
export function readable(c, ground, want) { if (ratio(c, ground) >= want) return c; const end = lum(ground) > 0.18 ? '#000000' : '#ffffff'; for (let k = 0.08; k <= 1; k += 0.08) { const z = mix(c, end, k); if (ratio(z, ground) >= want) return z; } return end; }
const hsl = (h) => { const [r, g, b] = rgb(h).map((v) => v / 255), M = Math.max(r, g, b), m = Math.min(r, g, b), d = M - m, l = (M + m) / 2; return [d ? (M === r ? ((g - b) / d + 6) % 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4) * 60 : 0, d ? d / (1 - Math.abs(2 * l - 1)) : 0, l]; };
const fromHsl = ([H, s, l]) => { const c = (1 - Math.abs(2 * l - 1)) * s, x = c * (1 - Math.abs(((H / 60) % 2) - 1)), m = l - c / 2, [r, g, b] = H < 60 ? [c, x, 0] : H < 120 ? [x, c, 0] : H < 180 ? [0, c, x] : H < 240 ? [0, x, c] : H < 300 ? [x, 0, c] : [c, 0, x]; return to([r, g, b].map((v) => (v + m) * 255)); };
/** the same colour family in another hue: for "make it blue" the ground keeps its lightness */
const tint = (c, H, k) => { const [, s, l] = hsl(c); return fromHsl([H, Math.min(1, s * k), l]); };

/** whatever Claude wrote -> tokens that are complete and can be read */
export function tokens(x, base) {
  const d = { ...DEFAULT, ...(base || {}) }, t = {}; x = x && typeof x === 'object' ? x : {};
  for (const k of ['bg', 'ink', 'soft', 'card', 'line', 'accent', 'on', 'dark', 'ondark']) t[k] = hex(x[k]) || hex(d[k]) || DEFAULT[k];
  for (const k of ['head', 'body']) t[k] = FONTS[x[k]] ? x[k] : FONTS[d[k]] ? d[k] : 'grotesk';
  const num = (v, a, b, z) => (typeof v === 'number' && Number.isFinite(v) ? Math.max(a, Math.min(b, v)) : z); t.radius = num(x.radius, 0, 32, d.radius); t.h = num(x.h, 0.6, 1.7, d.h); t.t = num(x.t, 0.85, 1.3, d.t);
  t.ink = readable(t.ink, t.bg, 9); t.ink = ratio(t.ink, t.card) < 7 ? readable(t.ink, t.card, 7) : t.ink; if (Math.abs(lum(t.card) - lum(t.bg)) > 0.55) t.card = mix(t.bg, lum(t.bg) > 0.4 ? '#ffffff' : '#808080', lum(t.bg) > 0.4 ? 0.7 : 0.14);
  t.ink = readable(t.ink, t.card, 7); t.soft = readable(readable(t.soft, t.bg, 4.8), t.card, 4.8); if (lum(t.dark) > 0.2) t.dark = mix(t.ink, '#000000', lum(t.ink) > 0.3 ? 0.9 : 0); t.ondark = readable(lum(t.ondark) < 0.4 ? '#f1f4f4' : t.ondark, t.dark, 7);
  if (ratio(t.on, t.accent) < 4.5) t.on = ratio('#ffffff', t.accent) >= 4.5 ? '#ffffff' : ratio('#0b0f10', t.accent) >= 4.5 ? '#0b0f10' : t.on; if (ratio(t.on, t.accent) < 4.5) t.accent = readable(t.accent, t.on, 4.5);
  t.link = readable(t.accent, t.bg, 4.6); t.glow = readable(t.accent, t.dark, 4.6);                       // the accent as WORDS on the light and on the dark ground
  return t;
}
export const vars = (t) => `:root{--bg:${t.bg};--ink:${t.ink};--soft:${t.soft};--card:${t.card};--line:${t.line};--accent:${t.accent};--on:${t.on};--link:${t.link};--dark:${t.dark};--ondark:${t.ondark};--glow:${t.glow};--head:${FONTS[t.head]};--body:${FONTS[t.body]};--r:${t.radius}px;--h:${t.h};--t:${t.t};color-scheme:${lum(t.bg) < 0.2 ? 'dark' : 'light'}}/*look*/`;
/** the css of a thing with another look in front */
export const redress = (css, t) => { const i = S(css).indexOf('/*look*/'); return vars(t) + (i < 0 ? S(css) : S(css).slice(i + 8)); };

/* ---------------------------------------------------------------- his words -> another look, no call */
const HUE = { red: 2, crimson: 348, burgundy: 345, orange: 24, terracotta: 14, amber: 38, yellow: 48, olive: 70, lime: 84, green: 142, emerald: 156, mint: 160, forest: 140, teal: 176, turquoise: 178, cyan: 190, sky: 200, blue: 216, navy: 220, indigo: 240, purple: 272, violet: 264, lavender: 262, magenta: 310, pink: 335, rose: 345, brown: 22, beige: 36, cream: 42, grey: -1, gray: -1, black: -2, white: -3, gold: 44, silver: -1 };
export const COLOR = new RegExp(`\\b(${Object.keys(HUE).join('|')})\\b`, 'i');
export function dark(t) { if (lum(t.bg) < 0.12) return tokens({ ...t, bg: mix(t.bg, '#000000', 0.45), card: mix(t.card, '#000000', 0.35), dark: mix(t.dark, '#000000', 0.45) }, t); const [H, s] = hsl(t.accent), g = (l, k) => fromHsl([H, Math.min(0.35, s * k), l]); return tokens({ ...t, bg: g(0.055, 0.4), card: g(0.1, 0.35), line: g(0.2, 0.3), ink: '#f3f5f5', soft: g(0.74, 0.16), dark: g(0.03, 0.4), ondark: '#f3f5f5', accent: lum(t.accent) < 0.12 ? fromHsl([H, Math.min(1, s), 0.56]) : t.accent, on: t.on }, t); }
export function light(t) { if (lum(t.bg) > 0.75) return tokens({ ...t, bg: '#ffffff', card: mix(t.accent, '#ffffff', 0.94) }, t); const [H, s] = hsl(t.accent), g = (l, k) => fromHsl([H, Math.min(0.4, s * k), l]); return tokens({ ...t, bg: g(0.975, 0.3), card: '#ffffff', line: g(0.87, 0.2), ink: g(0.09, 0.3), soft: g(0.33, 0.14), dark: g(0.1, 0.35), ondark: '#f3f5f5' }, t); }
export function colour(t, word) {
  const H = HUE[S(word).toLowerCase()]; if (H == null) return null; if (H === -2) return dark(t); if (H === -3) return light(t); const night = lum(t.bg) < 0.2, [, s, l] = hsl(t.accent), L = { navy: 0.24, burgundy: 0.28, brown: 0.3, forest: 0.24, olive: 0.3, crimson: 0.4, beige: 0.42, cream: 0.42, gold: 0.4, yellow: 0.52, amber: 0.5, lavender: 0.6, pink: 0.55, sky: 0.45, lime: 0.42, cyan: 0.4, mint: 0.38 }[S(word).toLowerCase()];
  const a = H < 0 ? fromHsl([210, 0.04, night ? 0.62 : 0.32]) : fromHsl([H, Math.max(0.55, Math.min(0.9, s)), night ? Math.max(0.52, L || 0.56) : L || Math.max(0.34, Math.min(0.46, l))]), k = H < 0 ? 0 : 1, hh = H < 0 ? 210 : H;
  return tokens({ ...t, accent: a, on: '#ffffff', bg: tint(t.bg, hh, k), card: tint(t.card, hh, k), line: tint(t.line, hh, k), soft: tint(t.soft, hh, k), ink: tint(t.ink, hh, k), dark: tint(t.dark, hh, k), ondark: t.ondark }, t);
}
export const fonts = (t, word) => { const w = S(word).toLowerCase(), pick = /serif/.test(w) && !/sans/.test(w) ? (t.head === 'oldstyle' ? ['baskerville', 'gill'] : ['oldstyle', 'humanist']) : /sans|modern|clean/.test(w) ? (t.head === 'grotesk' ? ['neo', 'neo'] : ['grotesk', 'grotesk']) : /elegant|fancy|classy|luxur/.test(w) ? ['didone', 'neo'] : /round|friendly|playful|fun/.test(w) ? ['rounded', 'system'] : /bold|strong|heavy|condensed|narrow/.test(w) ? ['condensed', 'grotesk'] : /typewriter|retro/.test(w) ? ['typewriter', 'grotesk'] : /hand/.test(w) ? ['hand', 'grotesk'] : PAIRS[(PAIRS.findIndex((p) => p[0] === t.head) + 1) % PAIRS.length]; return tokens({ ...t, head: pick[0], body: pick[1] }, t); };
/** three ways to see it: his own, its night or day, and another hue with another type */
export const three = (t, more) => { const L = (Array.isArray(more) ? more : []).filter((x) => x && x.tokens).slice(0, 2).map((x) => ({ name: S(x.name).slice(0, 40) || 'Other', tokens: tokens({ ...x.tokens, h: t.h, t: t.t }, t) })); if (!L.length) L.push({ name: lum(t.bg) < 0.2 ? 'Day' : 'Night', tokens: lum(t.bg) < 0.2 ? light(t) : dark(t) }); if (L.length < 2) { const [H] = hsl(t.accent), w = Object.entries(HUE).filter(([, v]) => v >= 0).sort((a, b) => Math.abs(((a[1] - H - 150 + 540) % 360) - 180) - Math.abs(((b[1] - H - 150 + 540) % 360) - 180))[0][0]; L.push({ name: w[0].toUpperCase() + w.slice(1), tokens: fonts(colour(t, w), '') }); } return L; };
