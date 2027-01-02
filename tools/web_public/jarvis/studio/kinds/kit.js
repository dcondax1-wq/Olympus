// KINDS, the shared kit (PAPERS, 2027-01-02): hearing a wish, colors and type, blanks he can fill, and the small script every made paper carries. No DOM, no network, no clock except `today`.
// A kind = { id, hears(text, { now }) -> spec | null, plan(spec), build(spec) -> { css, sections }, change(spec, text) -> spec | null, say(spec), brief, files(spec) }. A spec is plain JSON and the same spec always draws the same thing.
export const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : '');
export const usd = (n) => (n < 0 ? '-$' : '$') + Math.abs(Math.round(n)).toLocaleString('en-US');
export const usd2 = (n) => Number.isInteger(n) && Math.abs(n) >= 100 ? usd(n) : (n < 0 ? '-$' : '$') + Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const SMALL = new Set(['a', 'an', 'and', 'at', 'by', 'for', 'from', 'in', 'of', 'on', 'or', 'the', 'to', 'with', 'my']);
export const title = (s) => String(s || '').trim().split(/\s+/).map((w, i) => (i && SMALL.has(w.toLowerCase()) ? w.toLowerCase() : /[A-Z]/.test(w.slice(1)) ? w : cap(w))).join(' ');
export const hash = (s) => { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; };
export const rng = (seed) => { let a = (typeof seed === 'number' ? seed : hash(seed)) >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
export const pick = (r, L) => L[Math.floor(r() * L.length)];
export const shuffle = (r, L) => { const a = L.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
export const clone = (o) => JSON.parse(JSON.stringify(o));
export const list = (L, w = 'and') => (L.length < 2 ? L.join('') : L.slice(0, -1).join(', ') + ` ${w} ` + L[L.length - 1]);
export const plural = (n, w, ws) => `${n} ${n === 1 ? w : ws || w + 's'}`;

/* ------------------------------------------------------------------ hearing */
const ONES = { zero: 0, a: 1, an: 1, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, thirteen: 13, fourteen: 14, fifteen: 15, sixteen: 16, seventeen: 17, eighteen: 18, nineteen: 19, twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60, seventy: 70, eighty: 80, ninety: 90 };
const WORDN = Object.keys(ONES).filter((w) => w.length > 2).join('|');
/** "three thousand five hundred" -> 3500 inside a sentence, so every rule below reads digits only */
export function digits(text) {
  return String(text || '').replace(/(\d),(?=\d{3}\b)/g, '$1').replace(/\b(\d+(?:\.\d+)?) (thousand|hundred|million)\b/gi, (m, n, w) => String(Math.round(n * { thousand: 1e3, hundred: 100, million: 1e6 }[w.toLowerCase()]))).replace(new RegExp(`\\b(?:\\ba )?(?:(?:${WORDN}|hundred|thousand)(?:[ -]and[ -]|[ -])?)+\\b`, 'gi'), (m) => {
    const tail = /[ -]$/.test(m) ? ' ' : '', W = m.toLowerCase().trim().split(/[ -]+/).filter((w) => w !== 'and' && w !== 'a'); let sum = 0, cur = 0, got = false;
    for (const w of W) { if (w === 'hundred') { cur = (cur || 1) * 100; got = true; } else if (w === 'thousand') { sum += (cur || 1) * 1000; cur = 0; got = true; } else if (w in ONES) { cur += ONES[w]; got = true; } }
    return got ? (/ and $/i.test(m) ? `${sum + cur} and ` : sum + cur + tail) : m;
  }).replace(/(\d+(?:\.\d+)?)\s*k\b/gi, (m, n) => String(Math.round(n * 1000))).replace(/\b(\d+) thousand\b/gi, (m, n) => String(n * 1000)).replace(/\b(\d+) hundred\b/gi, (m, n) => String(n * 100));
}
/** what is left when the politeness is gone */
export const plain = (text) => { let t = String(text || '').replace(/[\u2018\u2019]/g, "'").replace(/[\u201c\u201d]/g, '"').replace(/\s+/g, ' ').trim(), w; do { w = t; t = t.replace(/^(?:(?:hey|ok|okay|yo|hi|so|and|now|well|alright|please|jarvis|sir|then|also|next|actually|uh|um|like)\b[,.! ]*)+/i, '').replace(/^(?:can|could|would|will) you (?:please |just |also |maybe )?/i, '').replace(/^(?:i(?:'d| would) like (?:you )?(?:to )?|i want you to |i need you to |i want to (?=make|build|write|create|design|plan|start)|let'?s |go ahead and |help me (?:to )?|try to |just )/i, ''); } while (t !== w); return t.replace(/[\s.!?]+$/, '').replace(/,? (?:please|for me|thanks|thank you|jarvis|sir|right now|real quick)$/i, '').trim(); };
const VERB = '(?:make|build|write|create|design|draft|plan|generate|prepare|draw|give|get|need|want|produce|do|compose|sketch|set up|put together|come up with|work out|i need|i want|i could use|whip up|code|print|start|organi[sz]e|map out|cook up|invent)';
const NOT = /^(?:what|who|when|where|why|how|is|are|was|were|does|did|should|which|show|open|read|find|delete|remove|send|close|cancel|play|call|text|remind|add|mark|move|tell|explain|search|pay|buy|finish|complete|check|where's|what's|change|edit|update|share|email my)\b/i;
/** Is this a wish for <noun>? -> the words after the noun (may be ''), or null. Questions, "open my ..." and orders about his own lists are never one. o.bare: "a quiz about space" without a verb counts too */
export function wish(text, noun, o = {}) {
  const t = plain(text); if (!t || t.length > 600 || NOT.test(t)) return null;
  const N = `(?:${noun})`, m = new RegExp(`^${VERB}\\b(?: (?:me|us|him|her|them|up))?(?: (?:a|an|the|my|our|some|one|another|new|full|quick|simple|little|good|great|nice|fun|cool|really|real|short|long|complete|detailed|professional|free|whole|proper|beautiful|modern|small|big|few|couple of|first|whole|basic|better|best|clean|fancy|funny|easy|hard|tough|crazy|awesome|sick|\\d+[- ]?\\w*))*\\s+((?:(?!\\b(?:for|about|on|to|with|from|of|called|named|that|where)\\b)[\\w'&$%-]+\\s+){0,5}?)${N}\\b[,:]?\\s*(.*)$`, 'i').exec(t);
  if (m) return { pre: m[1].trim(), rest: m[m.length - 1].trim(), all: t };
  if (o.bare === false) return null; if (new RegExp(`^(?:my |the |new )?${N}$`, 'i').test(t) && o.alone) return { pre: '', rest: '', all: t };
  const b = new RegExp(`^(?:a |an |one |\\d+[- ]\\w+ )?((?:(?!\\b(?:for|about|on|to|with|from|of|my|the|called|that|is|was)\\b)[\\w'&$%-]+\\s+){0,2}?)${N}\\b(?:\\s+((?:for|about|on|to|called|named|with|in)\\b.*)|)$`, 'i').exec(t);
  if (b && o.lone && b[1] && !/^(?:my|the|our|his|her|their|good|nice|great|skipped|done|did|finished|missed|no) /i.test(t)) return { pre: b[1].trim(), rest: (b[2] || '').trim(), all: t };
  return b && (b[2] || /^(?:a|an|one|\d)/i.test(t)) ? { pre: b[1].trim(), rest: (b[2] || '').trim(), all: t } : null;
}
const END = '(?= (?:with|in|on|at|for|by|that|which|who|called|named|and (?:make|add|include|give|put)|from|so|because|this|next|tomorrow|over|under|starting|using)\\b|[,.;:]|$)';
export const after = (t, w) => { const m = new RegExp(`\\b(?:${w}) (?:the |a |an |my |our |some )?(.+?)${END}`, 'i').exec(t || ''); return m ? m[1].trim() : ''; };
export const named = (t) => { const m = /\b(?:called|named|name it|call it|titled|by the name of) ["']?(.+?)["']?(?= (?:with|in|for|that|and (?:make|add|give|include)|at|on|from)\b|[,.;]|$)/i.exec(t || ''); return m ? title(m[1]).slice(0, 60) : ''; };
export const money = (t) => { const m = /\$ ?(\d+(?:\.\d+)?)|\b(\d+(?:\.\d+)?) ?(?:dollars?|bucks|usd)\b/i.exec(digits(t)); return m ? +(m[1] || m[2]) : 0; };
export const count = (t, w) => { const m = new RegExp(`\\b(\\d+)[- ]?(?:${w})\\b`, 'i').exec(digits(t)); return m ? +m[1] : 0; };
export const place = (t) => { const m = /\b(?:in|near|around|at) ((?:[A-Z][\w.'-]*)(?:[ ,]+(?:[A-Z][\w.'-]*|de|of|la|el))*)/.exec(String(t || '').replace(/\b(?:January|February|March|April|May|June|July|August|September|October|November|December|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b/g, '')); return m ? m[1].replace(/[ ,]+$/, '') : ''; };

/* ------------------------------------------------------------------ dates: text in, 'YYYY-MM-DD' out; the clock comes from outside */
const MON = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'], WD = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'];
export const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
export const from = (s) => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d, 12); };
export const plus = (s, n) => { const d = from(s); d.setDate(d.getDate() + n); return iso(d); };
export const nice = (s, o) => from(s).toLocaleDateString('en-US', o || { weekday: 'long', month: 'long', day: 'numeric' });
export const today = (c) => iso(new Date((c && c.now) || Date.now()));
export function dateIn(text, now) {
  const t = digits(text).toLowerCase(); let m;
  if ((m = new RegExp(`\\b(${MON.map((x) => x.slice(0, 3)).join('|')})[a-z]*\\.? (\\d{1,2})(?:st|nd|rd|th)?\\b(?!:)`).exec(t))) { const k = MON.findIndex((x) => x.startsWith(m[1])), y = from(now).getFullYear(); let d = new Date(y, k, +m[2], 12); if (iso(d) < now) d = new Date(y + 1, k, +m[2], 12); return iso(d); }
  if ((m = /\b(\d{1,2})\/(\d{1,2})(?:\/(\d{2,4}))?\b/.exec(t)) && +m[1] <= 12 && +m[2] <= 31) { const y = m[3] ? (+m[3] < 100 ? 2000 + +m[3] : +m[3]) : from(now).getFullYear(); let d = new Date(y, m[1] - 1, +m[2], 12); if (!m[3] && iso(d) < now) d = new Date(y + 1, m[1] - 1, +m[2], 12); return iso(d); }
  if (/\btomorrow\b/.test(t)) return plus(now, 1); if (/\btoday|tonight\b/.test(t)) return now; if (/\bnext week(?!end)\b/.test(t)) return plus(now, (8 - from(now).getDay()) % 7 || 7);
  if (/\bnext weekend\b/.test(t)) return plus(now, ((6 - from(now).getDay() + 7) % 7) + 7); if (/\bthis weekend|the weekend\b/.test(t)) return plus(now, (6 - from(now).getDay() + 7) % 7);
  if ((m = new RegExp(`\\b(next )?(${WD.join('|')})s?\\b`).exec(t))) { const k = (WD.indexOf(m[2]) - from(now).getDay() + 7) % 7 || 7; return plus(now, k); }
  if ((m = /\bin (\d+) (day|week|month)s?\b/.exec(t))) return plus(now, m[1] * (m[2] === 'day' ? 1 : m[2] === 'week' ? 7 : 30));
  return '';
}
export const monthIn = (t) => MON.findIndex((x) => new RegExp(`\\b${x === 'may' ? '(?:in|this|next) may' : x}\\b`, 'i').test(t || ''));
export const MONTHS = MON.map(cap), DAYS = WD.map(cap);

/* ------------------------------------------------------------------ color */
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), hex = (a) => '#' + a.map((x) => Math.max(0, Math.min(255, Math.round(x))).toString(16).padStart(2, '0')).join('');
export const mix = (a, b, k) => { const A = rgb(a), B = rgb(b); return hex(A.map((x, i) => x + (B[i] - x) * k)); };
const lum = (h) => { const [r, g, b] = rgb(h).map((v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
export const contrast = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
/** the same color, moved toward white or black until it can be read on bg */
export const legible = (c, bg, want = 4.6) => { const to = lum(bg) > 0.22 ? '#000000' : '#ffffff'; let k = 0, x = c; while (contrast(x, bg) < want && k < 1) { k += 0.04; x = mix(c, to, k); } return x; };
export const inkOn = (c) => (contrast('#ffffff', c) >= 4.5 ? '#ffffff' : contrast('#0b0d10', c) >= contrast('#ffffff', c) ? '#0b0d10' : '#ffffff');
export const PAINT = { red: '#d1322b', blue: '#2468e5', navy: '#1f3a78', green: '#1d8a55', teal: '#0f8a8c', orange: '#e2601c', pink: '#d93a7d', purple: '#7a4be0', violet: '#7a4be0', black: '#23272e', grey: '#6a7482', gray: '#6a7482', brown: '#8a5536', mint: '#3fb68b', coral: '#f0655a', turquoise: '#14a3a8', sky: '#3d9be9', lime: '#6fa51e', maroon: '#8a2136', white: '#dfe5ec' };
/* looks for papers: [screen ground, card, ink, soft ink, line] dark and light, one accent, a heading face and a text face. Apple's own faces first, so nothing has to load */
export const LOOKS = {
  ledger: { dark: ['#0a1512', '#12211c', '#e8f2ec', '#9fb8ac', '#23382f'], light: ['#f3f7f4', '#ffffff', '#10241b', '#4d6358', '#d3dfd8'], acc: '#2fae78', d: '"Avenir Next Condensed","Barlow Condensed","Arial Narrow",sans-serif', dw: 700, t: '"Avenir Next","Segoe UI",system-ui,sans-serif', r: 6 },
  harbor: { dark: ['#091320', '#102033', '#e6eef8', '#9db1c9', '#20344c'], light: ['#eff4fa', '#ffffff', '#0e2036', '#4b6079', '#cfdbe8'], acc: '#3f8cf0', d: '"Helvetica Neue",Arial,sans-serif', dw: 700, t: '"Helvetica Neue",Arial,sans-serif', r: 2 },
  rose: { dark: ['#1a0c14', '#281420', '#f8e9f0', '#c6a3b4', '#432537'], light: ['#fbf3f6', '#ffffff', '#2c1220', '#755365', '#ead5de'], acc: '#e0487f', d: 'Didot,"Bodoni 72","Playfair Display",Georgia,serif', dw: 500, t: '"Avenir Next","Segoe UI",system-ui,sans-serif', r: 0 },
  signal: { dark: ['#101114', '#1b1d22', '#f4f4f5', '#a9adb6', '#30333b'], light: ['#ffffff', '#f4f5f7', '#121316', '#565b66', '#d9dce2'], acc: '#f0512d', d: 'Futura,"Century Gothic","Trebuchet MS",sans-serif', dw: 700, t: '"Helvetica Neue",Arial,sans-serif', r: 0 },
  press: { dark: ['#12130f', '#1d1f19', '#f1f1ea', '#adb0a2', '#33362c'], light: ['#f7f8f4', '#ffffff', '#1a1c16', '#565a4d', '#d9dccf'], acc: '#4f8a3a', d: '"Iowan Old Style",Charter,"Palatino Linotype",Georgia,serif', dw: 700, t: 'Charter,"Iowan Old Style",Georgia,serif', r: 3 },
  round: { dark: ['#101226', '#1a1d3a', '#eef0ff', '#a9aed6', '#2d3160'], light: ['#f3f5ff', '#ffffff', '#171a3a', '#565c8a', '#d6daf2'], acc: '#4d7cff', d: 'ui-rounded,"SF Pro Rounded","Arial Rounded MT Bold",Nunito,system-ui,sans-serif', dw: 800, t: 'ui-rounded,"SF Pro Rounded",Nunito,system-ui,sans-serif', r: 18 },
};
export const LOOK_IDS = Object.keys(LOOKS);
/** the colors of a spec, always readable: { bg, card, ink, soft, line, acc, on (text on acc), dark } */
export function skin(spec) {
  const L = LOOKS[spec.look] || LOOKS.ledger, dark = spec.mode !== 'light', [bg, card, ink, soft, line] = dark ? L.dark : L.light, raw = spec.accent || L.acc, acc = legible(legible(raw, bg), card);
  return { bg, card, ink, soft: legible(soft, card), line, acc, fill: raw, on: inkOn(acc), dark, d: L.d, dw: L.dw, t: L.t, r: L.r, k: spec.scale || 1 };
}
/** the ground every paper stands on. 17 px text, 44 px targets, prints on white */
export const base = (s) => `:root{--bg:${s.bg};--card:${s.card};--ink:${s.ink};--soft:${s.soft};--line:${s.line};--acc:${s.acc};--on:${s.on};--d:${s.d};--t:${s.t};--r:${s.r}px;color-scheme:${s.dark ? 'dark' : 'light'}}
html,body{background:var(--bg)}html{scrollbar-width:none}body{margin:0;padding:0;color:var(--ink);font:400 ${Math.round(17 * s.k)}px/1.5 var(--t);overflow-x:hidden;overflow-wrap:break-word;-webkit-font-smoothing:antialiased;-webkit-text-size-adjust:100%}*,*::before,*::after{box-sizing:border-box}
h1,h2,h3{font-family:var(--d);font-weight:${s.dw};line-height:1.08;margin:0;text-wrap:balance;letter-spacing:0}h1{font-size:clamp(38px,9.5vw,76px)}h2{font-size:clamp(26px,5.6vw,38px);margin:0 0 14px}h3{font-size:1.14em;line-height:1.25}p{margin:0 0 .7em;text-wrap:pretty;max-width:66ch}ul,ol{margin:0;padding:0}li{list-style:none}
.s{width:min(100% - 36px,920px);margin:0 auto;padding:34px 0}.soft{color:var(--soft)}.num{font-variant-numeric:tabular-nums}button,input,select{font:inherit;color:inherit}button{min-height:44px;border:1px solid var(--line);border-radius:max(var(--r),8px);background:var(--card);padding:8px 16px;cursor:pointer;touch-action:manipulation}.go{background:var(--acc);color:var(--on);border-color:transparent;font-weight:600}
:focus-visible{outline:2px solid var(--acc);outline-offset:2px}table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:10px 8px 10px 0;border-bottom:1px solid var(--line);vertical-align:top}th{font-weight:600;color:var(--soft);font-size:.88em}td.n,th.n{text-align:right;padding-right:0;font-variant-numeric:tabular-nums;white-space:nowrap}
.blank{border:0;border-bottom:2px dashed var(--acc);color:var(--soft);padding:1px 3px;border-radius:0;outline-offset:3px;cursor:text;-webkit-user-select:text;user-select:text}.blank.in{border-bottom-style:solid;border-bottom-color:var(--line);color:inherit}
.tick{display:grid;grid-template-columns:28px 1fr;gap:12px;align-items:start;padding:11px 0;border-bottom:1px solid var(--line);cursor:pointer;min-height:44px}.tick input{appearance:none;-webkit-appearance:none;width:26px;height:26px;min-height:0;margin:0;border:2px solid var(--soft);border-radius:min(var(--r),8px);background:none;padding:0;cursor:pointer}.tick input:checked{background:var(--acc) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20' fill='none' stroke='${s.on === '#ffffff' ? 'white' : 'black'}' stroke-width='3'%3E%3Cpath d='M4 10.5l4 4 8-9'/%3E%3C/svg%3E") center/18px no-repeat;border-color:var(--acc)}.tick input:checked~span{color:var(--soft);text-decoration:line-through;text-decoration-thickness:1px}
[hidden]{display:none!important}@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}@media print{html,body{background:#fff;color:#000}.noprint{display:none!important}.s{width:100%;padding:12px 0;break-inside:avoid}}`;

/* ------------------------------------------------------------------ parts of the page */
/** a marked blank: a tap fills it, a word of his fills it too (spec.fill[key]) */
export const blank = (spec, key, label) => { const v = (spec.fill || {})[key]; return `<span class="blank${v ? ' in' : ''}" contenteditable="plaintext-only" role="textbox" spellcheck="false" data-k="${esc(key)}" aria-label="${esc(label)}">${esc(v || label)}</span>`; };
export const tick = (key, html) => `<label class="tick"><input type="checkbox" data-t="${esc(key)}"><span>${html}</span></label>`;
export const sec = (id, label, html, cls = '') => ({ id, label, html: `<section class="s ${cls}" id="${id}">${html}</section>` });
const safe = (x) => JSON.stringify(x === undefined ? null : x).replace(/</g, '\\u003c').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');
/** a function of ours as the script of the page, with its data */
export const run = (fn, ...a) => `<script>(${fn.toString().replace(/<\/script/gi, '<\\/script')})(${a.map(safe).join(',')})</script>`;
/* what every page remembers: blanks, ticks, numbers. In the closed frame KEEP / KEPT (make/frame.js), in the saved file the browser's own store */
export function memory(name) {
  const W = window, inFrame = typeof W.KEEP === 'function'; let S = {}; try { S = JSON.parse((inFrame ? W.KEPT : W.localStorage.getItem(name) || W.SEED) || '{}') || {}; } catch (e) { S = {}; }
  if (!S || typeof S !== 'object') S = {}; S.b = S.b || {}; S.t = S.t || {};
  let wait = 0; W.MEM = S; W.SAVE = () => { clearTimeout(wait); wait = setTimeout(() => { const s = JSON.stringify(S); try { if (inFrame) { if (s.length < 3900) W.KEEP(s); } else W.localStorage.setItem(name, s); } catch (e) { /* no room: it stays for this visit */ } }, 250); };
  const D = document; D.querySelectorAll('[data-k]').forEach((el) => { const k = el.dataset.k, was = el.textContent; if (!('contentEditable' in el) || el.contentEditable !== 'plaintext-only') el.contentEditable = 'true'; /* he typed it here, and later said something else: the newer one stays */ S.o = S.o || {}; if (S.b[k] && k in S.o && el.classList.contains('in') && was !== S.o[k]) { delete S.b[k]; delete S.o[k]; } if (S.b[k]) { el.textContent = S.b[k]; el.classList.add('in'); }
    el.addEventListener('focus', () => { if (!el.classList.contains('in')) { const r = D.createRange(); r.selectNodeContents(el); const s = W.getSelection(); s.removeAllRanges(); s.addRange(r); } });
    el.addEventListener('blur', () => { const v = el.textContent.trim(); if (!v || v === was && !el.classList.contains('in')) { if (!v) { el.textContent = el.getAttribute('aria-label'); el.classList.remove('in'); delete S.b[k]; } } else { if (!(k in S.o)) S.o[k] = was; S.b[k] = v.slice(0, 200); el.classList.add('in'); D.querySelectorAll('[data-k="' + k + '"]').forEach((o) => { if (o !== el) { o.textContent = v; o.classList.add('in'); } }); } W.SAVE(); });
    el.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); el.blur(); } }); el.addEventListener('paste', (e) => { e.preventDefault(); const x = (e.clipboardData || { getData: () => '' }).getData('text/plain').replace(/\s+/g, ' ').slice(0, 200); el.textContent = x; }); });
  D.querySelectorAll('[data-t]').forEach((el) => { el.checked = !!S.t[el.dataset.t]; el.addEventListener('change', () => { if (el.checked) S.t[el.dataset.t] = 1; else delete S.t[el.dataset.t]; W.SAVE(); W.dispatchEvent(new Event('ticks')); }); });
}
/** the last section carries the scripts, so nothing but the page itself is in the list of parts */
export const withScript = (sections, ...scripts) => { const L = sections.slice(), z = L[L.length - 1]; L[L.length - 1] = { ...z, html: z.html + scripts.join('') }; return L; };
/** the whole thing as one file that opens anywhere and prints */
export const asFile = (name, built, lang = 'en') => ({ page: 1, name, type: 'text/html', text: `<!doctype html><html lang="${lang}"><head><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; media-src data: blob:; form-action 'self' mailto:; base-uri 'none'"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>${esc(name.replace(/\.html$/, ''))}</title><style>${built.css}</style></head><body>${built.sections.map((s) => s.html).join('\n')}</body></html>` });
export const slug = (s) => String(s || 'page').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 50) || 'page';
export const csv = (rows) => '\ufeff' + rows.map((r) => r.map((c) => { let s = String(c == null ? '' : c); if (/^[=+@\t]/.test(s)) s = "'" + s; return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; }).join(',')).join('\r\n');

/* ------------------------------------------------------------------ changes every kind understands. -> spec with .did = what changed in plain words, or null */
const STYLE = { modern: 'harbor', clean: 'harbor', minimal: 'harbor', simple: 'harbor', professional: 'harbor', corporate: 'harbor', serious: 'harbor', elegant: 'rose', fancy: 'rose', classy: 'rose', luxury: 'rose', luxurious: 'rose', bold: 'signal', loud: 'signal', strong: 'signal', punchy: 'signal', classic: 'press', traditional: 'press', bookish: 'press', warm: 'press', fun: 'round', playful: 'round', friendly: 'round', cute: 'round', colorful: 'round', calm: 'ledger', fresh: 'ledger', natural: 'ledger' };
export function common(spec, text, o = {}) {
  const t = plain(text).toLowerCase(), s = clone(spec); delete s.did; let m; const ok = (did) => { s.did = did; s.v = (spec.v || 1) + 1; return s; };
  if ((m = /\b(?:call it|rename (?:it|this|that)? ?(?:to)?|change the (?:name|title) to|the (?:name|title) (?:is|should be)|name it|title it|it'?s called)\s+["']?(.{1,60}?)["']?$/i.exec(plain(text)))) { s.title = title(m[1]); s.named = true; return ok(`It is called ${s.title} now`); }
  if (/^(?:show me |give me |try |make it |i want |use )?(?:a |an |some )?(?:another|different|new|other|next) (?:look|style|design|theme|version)s?\b|^make it look different/.test(t)) { const L = o.looks || LOOK_IDS; s.look = L[(Math.max(0, L.indexOf(s.look)) + 1) % L.length]; delete s.accent; return ok('Another look'); }
  const look = /\b(?:make|turn|more|look|style|a little|bit|be|feel|less|too|needs?)\b/.test(t) || t.split(' ').length <= 3;
  if (look && (m = /\b(dark(?:er)?|black|night|light(?:er)?|bright(?:er)?|white)\b(?! (?:blue|green|red|pink|roast))/.exec(t)) && !/\b(?:text|words|too dark|too light|too bright)\b/.test(t)) { const d = /dark|black|night/.test(m[1]); if (s.mode === (d ? 'dark' : 'light') && /er$/.test(m[1])) { s.deep = (s.deep || 0) + 1; } s.mode = d ? 'dark' : 'light'; return ok(d ? 'Dark now' : 'Light now'); }
  if (/\btoo (?:dark)\b/.test(t)) { s.mode = 'light'; return ok('Light now'); } if (/\btoo (?:light|bright|white)\b/.test(t)) { s.mode = 'dark'; return ok('Dark now'); }
  if (look && (m = new RegExp(`\\b(${Object.keys(PAINT).filter((k) => k !== 'black' && k !== 'white').join('|')})\\b`).exec(t)) && t.split(' ').length <= 9) { s.accent = PAINT[m[1]]; return ok(`${cap(m[1])} it is`); }
  if ((m = /\b(bigger|larger|smaller)\b/.exec(t)) && (/\b(?:text|font|letters|type|words|headline|title|writing)\b/.test(t) || /^(?:make it |a bit |a little )?(?:bigger|larger|smaller)$/.test(t))) { s.scale = Math.max(0.85, Math.min(1.35, +((s.scale || 1) * (m[1] === 'smaller' ? 0.9 : 1.12)).toFixed(3))); return ok(m[1] === 'smaller' ? 'Smaller text' : 'Bigger text'); }
  if (look && (m = new RegExp(`\\b(${Object.keys(STYLE).join('|')})\\b`).exec(t)) && t.split(' ').length <= 7) { s.look = STYLE[m[1]]; delete s.accent; return ok(`A more ${m[1]} look`); }
  if ((m = /\b(?:no|i do(?:n.t| not) (?:want|need)|remove|delete|drop|take out|lose|without|hide|get rid of|cut) (?:the |that |this )?(.+?)(?: (?:section|part|page|slide))?$/.exec(t)) && o.parts) { const p = o.parts.find((x) => !x.stay && (x.label.toLowerCase().includes(m[1]) || x.id === m[1] || (x.words && x.words.test(m[1])))); if (p) { s.off = [...new Set([...(s.off || []), p.id])]; return ok(`${p.label} is out`); } }
  if ((m = /\b(?:bring back|put back|put|restore|add|show|include) (?:the |a |an |some )?(.+?)(?: (?:section|part|page|again|back))*$/.exec(t)) && o.parts && s.off && s.off.length) { const p = o.parts.find((x) => s.off.includes(x.id) && (x.label.toLowerCase().includes(m[1]) || x.id === m[1] || (x.words && x.words.test(m[1])))); if (p) { s.off = s.off.filter((x) => x !== p.id); return ok(`${p.label} is back`); } }
  return null;
}
/** "the client is Harbor Cafe", "my phone is ..." -> a blank gets filled. keys: { client: /client|customer/ } */
export function fill(spec, text, keys) {
  const m = /^(?:the |my |our |their |his |her |put |set (?:the )?|use |change (?:the )?)?(.{2,40}?) (?:is|are|to|should be|as|=|:) ["']?(.{1,120}?)["']?$/i.exec(plain(text)); if (!m) return null;
  for (const [k, v] of Object.entries(keys)) if (v.test(m[1])) { const s = clone(spec); s.fill = { ...(s.fill || {}), [k]: m[2].trim() }; s.did = `${cap(m[1].trim())}: ${m[2].trim()}`; s.v = (spec.v || 1) + 1; return s; }
  return null;
}
export const keep = (sections, spec) => sections.filter((x) => !(spec.off || []).includes(x.id));
