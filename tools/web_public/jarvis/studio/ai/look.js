// HOW A MADE THING LOOKS (STUDIOAI, 2027-01-02). The AI chooses colours and letters, this file makes them safe: every text readable on its ground, letters that are really here, one set of names (--bg, --brand ...) the whole
// stylesheet is written against. That is why "darker", "make it green", "another font", "bigger headline" need no AI: only the :root block changes (dress, tune).
// The css of a thing is blocks: /*@look*/ :root  /*@type*/ letters  /*@base*/ ours  /*@page*/ written by the AI  /*@mend*/ repairs. cssGet / cssSet read and replace one of them.
// Plain ES2020, no DOM. Test: node tests/test_studio_ai.mjs

/* ------------------------------------------------------------------ letters: the 28 OFL files in site60/f, and what each one is good for (the AI reads these words) */
export const FONTS = {
  'albert-sans': ['text', 'clean and light-footed, for calm modern services'], anton: ['head', 'very heavy, narrow, loud: gyms, garages, street food, posters'], anybody: ['head', 'wide and mechanical: cars, tuning, tech, esports'],
  archivo: ['both', 'a sturdy workhorse: trades, construction, newspapers'], atkinson: ['text', 'the easiest to read: clinics, older customers, public things'], 'bagel-fat-one': ['head', 'round, fat and funny: pets, children, donuts, parties'],
  'big-shoulders-display': ['head', 'tall and narrow like painted signs: barbers, breweries, workshops'], 'bricolage-grotesque': ['both', 'characterful and a bit handmade: gardens, studios, food, neighbourhood places'], caprasimo: ['head', 'soft fat serif from the seventies: diners, plumbers with humour, ice cream, records'],
  'familjen-grotesk': ['both', 'crisp and editorial: painters, architects, design'], figtree: ['text', 'friendly and plain: almost any body text'], gabarito: ['both', 'rounded and warm: coffee, tutoring, childcare, apps'], 'hanken-grotesk': ['text', 'neutral and precise: finance, software, law'],
  'instrument-sans': ['both', 'refined and quiet: interiors, photographers, consultants'], jost: ['both', 'geometric, nineteen-twenties: heating and cooling, salons, modern shops'], 'krona-one': ['head', 'wide and low: photography, fashion, film'], 'libre-franklin': ['text', 'plain American newspaper type: local services, politics, history'],
  outfit: ['both', 'smooth geometric: cleaning, start-ups, beauty'], 'red-hat-display': ['both', 'strong and friendly: roofing, moving, logistics'], rubik: ['both', 'soft corners, solid: shops, delivery, games'], shrikhand: ['head', 'a bold festive brush italic: bakeries, taco trucks, festivals'],
  'special-gothic-expanded': ['head', 'wide, heavy, confident: sport, law, big firms, music'], 'special-gothic': ['both', 'matter-of-fact poster type: galleries, magazines, events'], 'stint-condensed': ['head', 'narrow elegant slab: flowers, wine, weddings'], 'stint-expanded': ['head', 'wide elegant slab: hotels, bookshops, old trades'],
  'tenor-sans': ['head', 'slender and fashionable: hair, spa, jewellery'], unbounded: ['head', 'round and futuristic: electricity, science, clubs'], 'young-serif': ['head', 'warm old-style serif: bakeries, books, farms, restaurants'],
};
const HEAVY = new Set(['anton', 'bagel-fat-one', 'caprasimo', 'shrikhand', 'krona-one', 'tenor-sans', 'young-serif', 'stint-condensed', 'stint-expanded', 'special-gothic-expanded']);          // one weight only: never faked bold
const NARROW = new Set(['anton', 'big-shoulders-display', 'stint-condensed']), WIDE = new Set(['krona-one', 'unbounded', 'special-gothic-expanded', 'anybody', 'stint-expanded']);
export const fontId = (x) => { const k = String(x || '').toLowerCase().trim().replace(/[\s_]+/g, '-'); return FONTS[k] ? k : Object.keys(FONTS).find((f) => k && (f.startsWith(k) || k.startsWith(f))) || ''; };

/* ------------------------------------------------------------------ colours */
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
/** '#abc', 'abc123', 'rgb(1,2,3)' -> '#aabbcc' | '' */
export function hex(x) {
  const s = String(x || '').trim().toLowerCase(); let m = /^#?([0-9a-f]{3})$/.exec(s); if (m) return `#${[...m[1]].map((c) => c + c).join('')}`; m = /^#?([0-9a-f]{6})(?:[0-9a-f]{2})?$/.exec(s); if (m) return `#${m[1]}`;
  m = /^rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)/.exec(s); return m ? toHex([+m[1], +m[2], +m[3]]) : NAMED[s] || '';
}
export const NAMED = { red: '#c4281f', blue: '#1f4fc4', green: '#1c6b45', orange: '#d4541a', pink: '#c92f6e', black: '#15171a', white: '#ffffff', teal: '#0d6f73', brown: '#6b3f22', navy: '#1b2a5c', purple: '#5b3aa8', violet: '#6d3bd1', yellow: '#f2c230', grey: '#5c6470', gray: '#5c6470', cream: '#f6efe2', beige: '#e9dfcd', turquoise: '#12908c', lime: '#a8d820', burgundy: '#6e1b2e', olive: '#5d6431', mint: '#bfe6d2', coral: '#ef6a50', sky: '#3d9be0' };
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), toHex = (a) => `#${a.map((v) => clamp(Math.round(v), 0, 255).toString(16).padStart(2, '0')).join('')}`;
export const mix = (a, b, t) => { const x = rgb(a), y = rgb(b); return toHex(x.map((v, i) => v + (y[i] - v) * t)); };
export const light = (h) => { const [r, g, b] = rgb(h).map((v) => { const c = v / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
export const contrast = (a, b) => { const x = light(a), y = light(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
const isDark = (h) => light(h) < 0.2;
/** the same colour, moved towards black or white until it can be read on every ground given */
export function readable(c, grounds, need = 4.5) {
  const ok = (x) => grounds.every((g) => contrast(x, g) >= need); if (ok(c)) return c;
  for (const end of (grounds.reduce((s, g) => s + light(g), 0) / grounds.length < 0.18 ? ['#ffffff', '#000000'] : ['#000000', '#ffffff'])) for (let t = 0.06; t <= 1.001; t += 0.06) { const x = mix(c, end, Math.min(1, t)); if (ok(x)) return x; }
  return contrast('#ffffff', grounds[0]) > contrast('#0b0b0c', grounds[0]) ? '#ffffff' : '#0b0b0c';
}
const on = (c) => (contrast('#ffffff', c) >= contrast('#101114', c) ? '#ffffff' : '#101114');

/** whatever the AI (or nobody) gave -> a whole, readable look */
export function checkLook(l0, seed = 0) {
  const l = l0 && typeof l0 === 'object' ? l0 : {}, c = l.colours && typeof l.colours === 'object' && !Array.isArray(l.colours) ? l.colours : l.colors && typeof l.colors === 'object' ? l.colors : l, f = l.fonts && typeof l.fonts === 'object' ? l.fonts : l, d = PALETTES[Math.abs(seed) % PALETTES.length];
  let bg = hex(c.bg) || d.bg, panel = hex(c.panel) || '', ink = hex(c.ink) || '', brand = hex(c.brand) || (hex(c.bg) ? '' : d.brand), pop = hex(c.pop) || '';
  const dark = isDark(bg); for (let i = 0; i < 20 && (dark ? light(bg) > 0.075 : light(bg) < 0.5); i++) bg = mix(bg, dark ? '#000000' : '#ffffff', 0.12);          // a middle grey ground carries neither black nor white text well
  if (!panel || Math.abs(light(panel) - light(bg)) > 0.55) panel = mix(bg, dark ? '#ffffff' : '#000000', dark ? 0.08 : 0.045);
  ink = readable(ink || (dark ? '#f4f4f2' : '#16181c'), [bg, panel], 9); if (!brand) brand = dark ? '#ffb454' : '#1f4fc4';
  if (contrast(brand, bg) < 1.9) brand = readable(brand, [bg], 2.4); let onBrand = on(brand); if (contrast(onBrand, brand) < 4.5) { brand = readable(brand, [onBrand], 4.5); onBrand = on(brand); } if (!pop || contrast(pop, bg) < 1.2) pop = readable(pop || mix(brand, dark ? '#ffffff' : '#000000', 0.25), [bg], 1.6);
  const head = fontId(f.head || f.heading || f.display) || d.head, t = fontId(f.text || f.body), text = t && FONTS[t][0] !== 'head' ? t : FONTS[head][0] === 'both' && !t ? head : 'figtree';
  const r = Number.isFinite(+l.round) ? clamp(+l.round, 0, 32) : Number.isFinite(+l.corner) ? clamp(+l.corner, 0, 32) : d.round;
  return { name: words(l.name, 40) || d.name, why: words(l.why, 160), mark: words(l.mark || l.signature, 260), colours: { bg, panel, ink, brand, pop }, fonts: { head, text }, round: r, h: clamp(+l.h || 1, 0.7, 1.5), t: clamp(+l.t || 1, 0.85, 1.35) };
}
const words = (s, n) => String(s == null ? '' : s).replace(/[<>{}]/g, '').replace(/\s+/g, ' ').trim().slice(0, n);

/** ready directions: the planner may take one, turn it or make its own; "show me three looks" and a dead planner use them as they are */
export const PALETTES = [
  { name: 'Painted sign', bg: '#f3ead8', panel: '#e8dbc0', ink: '#1d1a16', brand: '#b3311f', pop: '#184a45', head: 'big-shoulders-display', text: 'archivo', round: 2, for: 'barber, brewery, workshop, butcher, old trade' },
  { name: 'Night shift', bg: '#0e1216', panel: '#171d23', ink: '#eef2f4', brand: '#ffb000', pop: '#4fb3ff', head: 'special-gothic-expanded', text: 'special-gothic', round: 4, for: 'garage, towing, security, gym, emergency service' },
  { name: 'Clear morning', bg: '#f5f9fb', panel: '#e4eff4', ink: '#10222c', brand: '#0b6a88', pop: '#f0743e', head: 'red-hat-display', text: 'figtree', round: 14, for: 'roofing, cleaning, windows, pool, moving' },
  { name: 'Kitchen garden', bg: '#f1f3e6', panel: '#e1e7cd', ink: '#1c2716', brand: '#31602c', pop: '#d9622b', head: 'bricolage-grotesque', text: 'bricolage-grotesque', round: 10, for: 'landscaping, farm shop, florist, outdoor' },
  { name: 'Fresh from the oven', bg: '#fff5ea', panel: '#fbe3ca', ink: '#37190d', brand: '#a8401a', pop: '#21654f', head: 'young-serif', text: 'figtree', round: 18, for: 'bakery, restaurant, catering, coffee' },
  { name: 'Quiet room', bg: '#f4f2ef', panel: '#e7e2dc', ink: '#23211f', brand: '#5f4b3f', pop: '#9a6b52', head: 'tenor-sans', text: 'instrument-sans', round: 0, for: 'salon, spa, interiors, therapist, wedding' },
  { name: 'Playground', bg: '#fff9dd', panel: '#ffe98f', ink: '#1f1b3a', brand: '#3d3bd6', pop: '#ef4a5f', head: 'bagel-fat-one', text: 'gabarito', round: 26, for: 'pets, children, party, toys, ice cream' },
  { name: 'Blueprint', bg: '#0f2347', panel: '#17305c', ink: '#eaf1ff', brand: '#ffd84d', pop: '#7fc4ff', head: 'familjen-grotesk', text: 'familjen-grotesk', round: 0, for: 'contractor, architect, engineer, electrician' },
  { name: 'Gallery wall', bg: '#ffffff', panel: '#f1f1f0', ink: '#111111', brand: '#111111', pop: '#e0392b', head: 'krona-one', text: 'instrument-sans', round: 0, for: 'photographer, portfolio, design, fashion' },
  { name: 'Street food', bg: '#ffdf3f', panel: '#ffd000', ink: '#1a1300', brand: '#c4221a', pop: '#0c6e5e', head: 'anton', text: 'archivo', round: 0, for: 'food truck, tacos, pizza, festival, poster' },
  { name: 'Evening paper', bg: '#faf7f2', panel: '#eee8dd', ink: '#1b1b1d', brand: '#23395b', pop: '#a4262c', head: 'stint-expanded', text: 'libre-franklin', round: 2, for: 'law, accounting, bookshop, hotel, history' },
  { name: 'Deep water', bg: '#062a2c', panel: '#0b3a3c', ink: '#e9f6f3', brand: '#5fe0b7', pop: '#ffcf70', head: 'outfit', text: 'outfit', round: 20, for: 'tech, diving, wellness, app, science' },
  { name: 'Wild flowers', bg: '#fdf1f3', panel: '#f8dfe5', ink: '#33131f', brand: '#a3204f', pop: '#2c6b57', head: 'stint-condensed', text: 'albert-sans', round: 6, for: 'flowers, wedding, gifts, cosmetics' },
  { name: 'Signal', bg: '#f4f4f0', panel: '#e5e5dd', ink: '#141414', brand: '#d4380d', pop: '#1e3a8a', head: 'special-gothic', text: 'special-gothic', round: 0, for: 'event, channel, club, magazine, school' },
  { name: 'Diner', bg: '#fdf6ec', panel: '#f5e3c8', ink: '#2c1a12', brand: '#0e6d6a', pop: '#e2572f', head: 'caprasimo', text: 'rubik', round: 16, for: 'plumber, diner, records, family service' },
  { name: 'Night sky', bg: '#0b0d1f', panel: '#151936', ink: '#eef0ff', brand: '#8fa2ff', pop: '#ffd27a', head: 'unbounded', text: 'hanken-grotesk', round: 18, for: 'space, music, esports, electricity, planetarium' },
];
/** the directions that fit these words best, the best first; seed turns the order among equals so two sites of one trade differ */
export function nearest(text, n = 3, seed = 0) { const t = ` ${String(text || '').toLowerCase()} `; return PALETTES.map((p, i) => ({ p, s: p.for.split(/,\s*/).reduce((a, w) => a + w.split(' ').reduce((b, x) => b + (x.length > 3 && t.includes(x.slice(0, Math.max(4, x.length - 2))) ? 2 : 0), 0), 0), r: ((i * 7 + seed * 5) % PALETTES.length) })).sort((a, b) => b.s - a.s || a.r - b.r).slice(0, n).map((x) => x.p); }

/* ------------------------------------------------------------------ the stylesheet: blocks */
const BLOCK = (n) => new RegExp(`/\\*@${n}\\*/([\\s\\S]*?)/\\*@/${n}\\*/\\n?`);
export const cssGet = (css, n) => { const m = BLOCK(n).exec(String(css || '')); return m ? m[1] : ''; };
export function cssSet(css, n, text) { const b = `/*@${n}*/${text}/*@/${n}*/\n`, rx = BLOCK(n); css = String(css || ''); return rx.test(css) ? css.replace(rx, () => b) : css + b; }

export function rootOf(look) {
  const c = look.colours, f = look.fonts, dark = isDark(c.bg), stack = (k) => `"${k}",system-ui,sans-serif`, single = HEAVY.has(f.head);
  const v = { bg: c.bg, panel: c.panel, ink: c.ink, soft: readable(mix(c.ink, c.bg, 0.3), [c.bg, c.panel], 4.6), line: mix(c.bg, c.ink, dark ? 0.22 : 0.16), brand: c.brand, 'on-brand': on(c.brand), 'brand-ink': readable(c.brand, [c.bg, c.panel], 4.5), pop: c.pop, 'on-pop': on(c.pop), deep: dark ? mix(c.bg, '#000000', 0.45) : mix(c.ink, c.brand, 0.18), 'on-deep': '#ffffff',
    head: stack(f.head), text: stack(f.text), 'head-w': single ? 400 : 750, 'head-lh': NARROW.has(f.head) ? 0.98 : 1.06, 'head-ls': WIDE.has(f.head) ? '-.03em' : NARROW.has(f.head) ? '0' : '-.02em', 'head-k': WIDE.has(f.head) ? 0.72 : NARROW.has(f.head) ? 1.22 : 1, r: `${look.round}px`, h: look.h || 1, t: look.t || 1, h1: 'calc(var(--h)*var(--head-k)*clamp(2.5rem,1.3rem + 5.6vw,5.9rem))', h2: 'calc(var(--h)*var(--head-k)*clamp(1.9rem,1.25rem + 2.9vw,3.5rem))', h3: 'calc(var(--h)*var(--head-k)*clamp(1.25rem,1.1rem + .6vw,1.6rem))' };
  v.deep = readable(v.deep, ['#ffffff'], 7); return `:root{${Object.entries(v).map(([k, x]) => `--${k}:${x}`).join(';')};color-scheme:${dark ? 'dark' : 'light'}}`;
}
export const typeOf = (look, data = {}) => [...new Set([look.fonts.head, look.fonts.text])].map((f) => (data[f] ? `@font-face{font-family:"${f}";src:url(${data[f]}) format("woff2");font-weight:${HEAVY.has(f) ? '400' : '100 900'};font-display:swap}` : '')).join('');

/** what every thing starts with: it only makes things safe and even, the character comes from the written part. The names in here are told to the AI (words.js) */
export const BASE = `*,*::before,*::after{box-sizing:border-box}html{font-size:calc(17px*var(--t));scroll-behavior:smooth;-webkit-text-size-adjust:100%;background:var(--bg)}body{margin:0;padding:0;background:var(--bg);color:var(--ink);font:400 1rem/1.6 var(--text);overflow-x:hidden;overflow-wrap:break-word;-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
h1,h2,h3,h4{margin:0;font-family:var(--head);font-weight:var(--head-w);line-height:var(--head-lh);letter-spacing:var(--head-ls);text-wrap:balance;overflow-wrap:break-word}h1{font-size:var(--h1);margin-bottom:.32em}h2{font-size:var(--h2);margin-bottom:.45em}h3{font-size:var(--h3);line-height:1.18;margin-bottom:.3em}
:where(p){margin:0}p{max-width:66ch;text-wrap:pretty}:where(p+p){margin-top:.85em}:where(p:has(>.btn),p+.btn){margin-top:1.5rem}ul,ol,dl,dd,figure,fieldset{margin:0;padding:0;border:0;min-width:0}ul,ol{list-style:none}a{color:inherit}img,svg,canvas{display:block;max-width:100%}img{width:100%;height:100%;object-fit:cover}svg{height:auto}:where(svg text:not([stroke])){stroke:none}table{border-collapse:collapse;width:100%}
section,header,footer{position:relative}section{padding:clamp(3.2rem,7.5vw,6.2rem) 0;scroll-margin-top:4rem}section:where(#menu,#bar){padding:0}section:where(#hero){padding:clamp(1.4rem,4vw,4rem) 0}footer:where([data-sec]),section:where(#foot){padding:clamp(2.8rem,6vw,4.6rem) 0}.wrap{width:min(100% - 2.5rem,1180px);margin-inline:auto}.scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
button{appearance:none;border:0;background:none;color:inherit;font:inherit;cursor:pointer;min-height:44px;padding:0 .8em;border-radius:0}[data-menu]{white-space:nowrap;flex:none}.btn{display:inline-flex;align-items:center;justify-content:center;gap:.6em;min-height:54px;padding:.85rem 1.6rem;border:0;border-radius:var(--r);background:var(--brand);color:var(--on-brand);font:650 1.05rem/1.2 var(--text);text-decoration:none;text-align:center;cursor:pointer;transition:transform .16s,filter .16s}.btn:hover{filter:brightness(1.08)}.btn:active{transform:scale(.98)}.btn.line{background:transparent;color:inherit;box-shadow:inset 0 0 0 2px currentColor}
label{display:block;font-weight:600}input,select,textarea{width:100%;min-height:52px;padding:.8rem 1rem;border:1.5px solid color-mix(in srgb,currentColor 34%,transparent);border-radius:min(var(--r),14px);background:color-mix(in srgb,currentColor 5%,transparent);color:inherit;font:inherit;font-size:max(16px,1rem)}textarea{min-height:120px}input[type=number]{min-width:6rem;padding-inline:.7rem .3rem}input[type=checkbox],input[type=radio]{width:22px;height:22px;min-height:0;padding:0;vertical-align:-.3em;accent-color:var(--brand)}input[type=range]{min-height:44px;padding:0;border:0;background:none;accent-color:var(--brand)}select option{color:#111;background:#fff}
summary{cursor:pointer;min-height:44px;display:flex;align-items:center;justify-content:space-between;gap:1rem;list-style:none;font-weight:650}summary::-webkit-details-marker{display:none}summary::after{content:"";flex:none;width:.6em;height:.6em;border:solid currentColor;border-width:0 2px 2px 0;transform:rotate(45deg);transition:transform .2s}details[open]>summary::after{transform:rotate(225deg)}
.blank{border-bottom:2px dashed currentColor;padding:0 .12em;opacity:.86}.note{font-size:.88rem;color:inherit;opacity:.78}:where(table,svg,ul,ol,dl,figure,div,output)+.note{margin-top:.8rem}[data-credits] a{display:inline!important;margin:0!important;padding:0!important;font-size:inherit!important}#bar{display:none}[hidden]{display:none!important}:focus-visible{outline:3px solid var(--brand-ink);outline-offset:3px}
@media(max-width:760px){#bar{position:fixed;z-index:40;inset:auto 0 0;display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:.6rem;padding:.6rem .9rem calc(.6rem + env(safe-area-inset-bottom));background:var(--bg);border-top:1px solid var(--line)}body:has(#bar) #menu a.btn{display:none}body:has(#bar) #foot{padding-bottom:calc(6.6rem + env(safe-area-inset-bottom))}table[data-stack],table[data-stack] tbody,table[data-stack] tr,table[data-stack] td,table[data-stack] tbody th{display:block;width:auto;text-align:left}table[data-stack] thead{display:none}table[data-stack] tr{padding:1rem 0;border-bottom:1px solid var(--line)}table[data-stack] td,table[data-stack] tbody th{padding:.15rem 0;border:0}table[data-stack] td[data-th]::before{content:attr(data-th) ': ';opacity:.72}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important;scroll-behavior:auto!important}}@media print{#bar,.nav-open{display:none!important}}`;

/** the whole css of a thing */
export const sheet = (look, { fonts = {}, page = '', mend = '' } = {}) => cssSet(cssSet(cssSet(cssSet(cssSet('', 'look', rootOf(look)), 'type', typeOf(look, fonts)), 'base', BASE), 'page', page), 'mend', mend);
/** another look on a finished thing: only the first two blocks change */
export const dress = (css, look, fonts) => cssSet(cssSet(css, 'look', rootOf(look)), 'type', typeOf(look, fonts));

/** his plain words -> the same look, changed; null = not about colour, letters or size. No AI is asked */
export function tune(look, said) {
  const t = ` ${String(said || '').toLowerCase().replace(/[^\p{L}\p{N}# ]+/gu, ' ').replace(/\s+/g, ' ')} `, c = look.colours, put = (x, say) => ({ look: checkLook({ ...look, ...x, colours: { ...c, ...(x.colours || {}) }, fonts: { ...look.fonts, ...(x.fonts || {}) } }), say });
  if (/\b(?:section|part|photo|picture|image|gallery|story|text about|write|add|remove|translate)\b/.test(t) && !/\b(?:background|colou?rs?)\b/.test(t)) return null;
  if (/\b(?:bigger|larger|huge|big) (?:head ?lines?|titles?|heading\w*)\b|\b(?:head ?lines?|titles?|headings?) (?:\w+ )?(?:bigger|larger)\b/.test(t)) return put({ h: (look.h || 1) * 1.16 }, 'The headlines are bigger.');
  if (/\b(?:smaller) (?:head ?lines?|titles?|heading\w*)\b|\b(?:head ?lines?|titles?|headings?) (?:\w+ )?smaller\b/.test(t)) return put({ h: (look.h || 1) * 0.87 }, 'The headlines are smaller.');
  if (/\b(?:bigger|larger) (?:text|letters|words|font|writing)\b|\b(?:text|letters|words|font|writing) (?:\w+ )?(?:bigger|larger)\b/.test(t)) return put({ t: (look.t || 1) * 1.1 }, 'The text is bigger.');
  if (/\bsmaller (?:text|letters|words|font|writing)\b|\b(?:text|letters|words|font|writing) (?:\w+ )?smaller\b/.test(t)) return put({ t: (look.t || 1) * 0.92 }, 'The text is smaller.');
  const col = Object.keys(NAMED).find((k) => t.includes(` ${k} `)) || (/#[0-9a-f]{3,6}\b/.exec(t) || [])[0];
  if (col && /\bbackground|\bground\b/.test(t)) { const g = hex(col), d = isDark(g) || light(g) < 0.3; return put({ colours: { bg: d ? mix(g, '#000000', 0.35) : mix(g, '#ffffff', 0.62), panel: '', ink: '' } }, `The background is ${col.startsWith('#') ? 'that colour' : col} now.`); }
  if (col && /\b(?:make|turn|colou?r|paint|buttons?|accents?|in|want|go|change|more)\b/.test(t)) return put({ colours: { brand: hex(col), pop: '' } }, `It is ${col.startsWith('#') ? 'in that colour' : col} now.`);
  if (/\b(?:darker|dark|black|night)\b/.test(t) && !isDark(c.bg)) { const g = mix(c.brand, '#000000', 0.84), d = light(g) > 0.03 ? mix(g, '#000000', 0.5) : g; return put({ colours: { bg: d, panel: '', ink: '', brand: readable(c.brand, [d], 2), pop: readable(c.pop, [d], 3) } }, 'It is dark now.'); }
  if (/\bdarker\b/.test(t)) return put({ colours: { bg: mix(c.bg, '#000000', 0.45), panel: '', ink: '' } }, 'It is darker.');
  if (/\b(?:lighter|light|bright|brighter|white)\b/.test(t) && isDark(c.bg)) return put({ colours: { bg: mix(c.brand, '#ffffff', 0.94), panel: '', ink: '', brand: readable(c.brand, ['#ffffff'], 4.5), pop: '' } }, 'It is light now.');
  if (/\b(?:lighter|brighter)\b/.test(t)) return put({ colours: { bg: mix(c.bg, '#ffffff', 0.6), panel: '', ink: '' } }, 'It is lighter.');
  if (/\bwarmer\b/.test(t)) return put({ colours: { bg: mix(c.bg, isDark(c.bg) ? '#2a1204' : '#ffe2bd', 0.35), panel: '', brand: mix(c.brand, '#d4541a', 0.35), pop: '' } }, 'The colours are warmer.');
  if (/\b(?:cooler|colder)\b/.test(t)) return put({ colours: { bg: mix(c.bg, isDark(c.bg) ? '#04182a' : '#d5e8f7', 0.35), panel: '', brand: mix(c.brand, '#1f6fc4', 0.35), pop: '' } }, 'The colours are cooler.');
  if (/\b(?:rounder|round|softer) (?:corners?|buttons?)\b|\brounder\b|\bcorners? (?:\w+ )?round/.test(t)) return put({ round: Math.max(18, look.round + 10) }, 'The corners are round.');
  if (/\b(?:sharp|square|straight|hard) (?:corners?|buttons?|edges?)\b/.test(t)) return put({ round: 0 }, 'The corners are square.');
  if (/\b(?:fonts?|lettering|typeface|letters)\b/.test(t) && /\b(?:another|other|different|change|new|more)\b/.test(t)) { const fun = /\b(?:fun|playful|funny|kids?)\b/.test(t), el = /\b(?:elegant|classy|fancy|serif|classic)\b/.test(t), mod = /\b(?:modern|clean|simple|tech\w*)\b/.test(t), bold = /\b(?:bold|strong|loud|heavy)\b/.test(t);
    const set = fun ? ['bagel-fat-one', 'caprasimo', 'shrikhand'] : el ? ['young-serif', 'tenor-sans', 'stint-expanded'] : mod ? ['outfit', 'instrument-sans', 'familjen-grotesk'] : bold ? ['anton', 'special-gothic-expanded', 'big-shoulders-display'] : ['bricolage-grotesque', 'young-serif', 'red-hat-display', 'special-gothic-expanded', 'caprasimo', 'familjen-grotesk'];
    const i = set.indexOf(look.fonts.head), head = set[(i + 1) % set.length]; return put({ fonts: { head, text: FONTS[head][0] === 'both' ? head : look.fonts.text } }, 'The headlines have other letters now.'); }
  return null;
}
/** three other looks for the same thing, far apart from each other and from the one it has */
export function others(look, about, n = 3) { const far = (a, b) => Math.abs(light(a.bg) - light(b.bg)) + (a.head === b.head ? 0 : 0.5) + rgb(a.brand).reduce((s, v, i) => s + Math.abs(v - rgb(b.brand)[i]), 0) / 500, out = [], has = { bg: look.colours.bg, brand: look.colours.brand, head: look.fonts.head };
  for (const p of nearest(about, 9)) { if (out.length >= n) break; if ([has, ...out].every((q) => far(p, q) > 0.55)) out.push(p); } return out.map((p) => checkLook({ name: p.name, colours: p, fonts: p, round: p.round })); }
