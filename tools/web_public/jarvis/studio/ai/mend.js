// CHECK AND REPAIR (STUDIOAI, 2027-01-02): what an AI wrote, made safe, whole and honest by code, without asking it again. Only what code cannot repair goes back to the AI (todo).
//   mendSection(section, ctx) -> { id, label, html, words, todo: ['too thin: 31 of 120 words', ...], pics: [{ key, q, alt }] }          ctx = { facts, said, ids, parts, kind }
//   mendCss(css) -> css          facts = { name, phone, email, address, hours, ... } he gave; said = every word of his (what he said himself is never an invention)
// Rules: no door to the outside (the closed frame of make/frame.js stands behind this), every tag closed, every link goes somewhere, every picture has words; never a made-up phone number, year, rating, licence or customer: those become marked blanks.
// Plain ES2020, no DOM. Test: node tests/test_studio_ai.mjs
import { idOf } from './marks.js';

export const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const VOID = /^(?:area|base|br|col|embed|hr|img|input|link|meta|param|source|track|wbr)$/i, TAG = /<!--[\s\S]*?-->|<(script|style|textarea)\b((?:"[^"]*"|'[^']*'|[^'">])*)>([\s\S]*?)<\/\1\s*>|<(\/?)([a-zA-Z][\w:-]*)((?:"[^"]*"|'[^']*'|[^'">])*)>/gi;
const OUT = /^(?:iframe|frame|frameset|object|embed|applet|link|meta|base|portal|fencedframe|html|head|body|title|main|audio|video|source|track|noscript|template|dialog-x)$/i;
/** what a blank is called on the page */
export const BLANKS = { name: 'your name', phone: 'your phone number', email: 'your email', address: 'your address', hours: 'your opening hours', licence: 'your licence number', insurance: 'confirm your insurance', since: 'the year you started', years: 'how many', price: 'your price', number: 'the real number', review: 'a real review goes here', person: 'the name', website: 'your website', social: 'your profile', date: 'the date', amount: 'the amount', company: 'the company', client: 'the client', proof: 'confirm this', town: 'your town' };
export const blankId = (k) => { const x = idOf(k).replace(/-/g, '_'), m = { tel: 'phone', telephone: 'phone', mobile: 'phone', mail: 'email', e_mail: 'email', license: 'licence', license_number: 'licence', licence_number: 'licence', street: 'address', location: 'address', opening_hours: 'hours', year: 'since', founded: 'since', business_name: 'name', owner: 'person', city: 'town', rate: 'price', fee: 'price' }; return m[x] || x; };
export const blankText = (k) => BLANKS[k] || (/^(?:what|when|where|who|how|which|why|a|an|any|one|if|his|her|their|our|my|yes|no)_/.test(k) ? k.replace(/_/g, ' ') : k.replace(/_/g, ' ').replace(/^(?!your|the)/, 'your '));
export const blank = (k, words) => `<span class="blank" data-blank="${esc(k)}">${esc(words || blankText(k))}</span>`;

/* ------------------------------------------------------------------ attributes */
const attrs = (s) => { const o = []; String(s || '').replace(/([^\s"'<>/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+)))?/g, (_, k, a, b, c) => { o.push([k.toLowerCase(), a !== undefined ? a : b !== undefined ? b : c]); return ''; }); return o; };
const get = (A, k) => { const x = A.find((a) => a[0] === k); return x ? x[1] || '' : null; }, del = (A, k) => A.filter((a) => a[0] !== k), set = (A, k, v) => [...del(A, k), [k, v]];
const back = (name, A, end) => `<${name}${A.map(([k, v]) => (v === undefined ? ` ${k}` : ` ${k}="${String(v).replace(/"/g, '&quot;')}"`)).join('')}${end ? ' /' : ''}>`;
const far = (u) => /^\s*(?:https?:)?\/\//i.test(u || ''), digits = (s) => String(s || '').replace(/\D/g, '');
const KEEPCASE = /^(?:viewbox|preserveaspectratio|gradientunits|gradienttransform|patternunits|patterntransform|clippathunits|maskunits|stddeviation|textlength|startoffset|pathlength|basefrequency|numoctaves|refx|refy|markerwidth|markerheight)$/, CASE = { viewbox: 'viewBox', preserveaspectratio: 'preserveAspectRatio', gradientunits: 'gradientUnits', gradienttransform: 'gradientTransform', patternunits: 'patternUnits', patterntransform: 'patternTransform', clippathunits: 'clipPathUnits', maskunits: 'maskUnits', stddeviation: 'stdDeviation', textlength: 'textLength', startoffset: 'startOffset', pathlength: 'pathLength', basefrequency: 'baseFrequency', numoctaves: 'numOctaves', refx: 'refX', refy: 'refY', markerwidth: 'markerWidth', markerheight: 'markerHeight' };

/* ------------------------------------------------------------------ claims nobody gave us (words on the page, never inside a tag) */
const N = String.raw`(?:\d[\d,.]*|one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen|twenty|thirty|forty|fifty|a hundred)`, THING = '(?:happy |satisfied |loyal |local |completed |finished |successful |five[- ]star |5[- ]star )*(?:customers?|clients?|homeowners?|famil(?:y|ies)|projects?|jobs?|roofs?|homes?|houses?|reviews?|members?|students?|patients?|weddings?|dogs?|cars?|installations?|installs?|deliveries|events?)';
const CLAIMS = [
  [/(\+?1?[-. (]{0,3}\b\d{3}[-. )]{1,3}\d{3}[-. ]\d{4}\b)/g, (m, c) => (c.facts.phone && digits(c.facts.phone).endsWith(digits(m).slice(-7)) ? m : blank('phone'))],
  [/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g, (m, c) => (String(c.facts.email || '').toLowerCase() === m.toLowerCase() ? m : blank('email'))],
  [/\b((?:since|est\.?|established(?: in)?|founded(?: in)?|opened in|in business since|serving [\w ,]{2,40}? since)\s+)((?:18|19|20)\d\d)\b/gi, (m, c, a, y) => (c.mine(y) ? m : `${a}${blank('since')}`)],
  [new RegExp(String.raw`\b((?:over|more than|nearly|almost|with|for|our|has)\s+)?(${N})(\+)?(\s*(?:plus\s+)?years?(?:['’])?\s+(?:of\s+(?:hands-on |combined |local |proven |professional )?(?:experience|service|trust|craft\w*|expertise|work)|in (?:the )?(?:business|trade|industry)|experience|serving))`, 'gi'), (m, c, a = '', n, p, t) => (c.mine(n) ? m : `${a}${blank('years')}${t}`)],
  [new RegExp(String.raw`\b(${N})\+?(\s+(?:${THING}))\b(?=[^.]{0,40}\b(?:served|trust|helped|finished|completed|done|built|and counting|so far|since|love)|\s*(?:served|trust us|completed|and counting|\+))`, 'gi'), (m, c, n, t) => (c.mine(n) ? m : `${blank('number')}${t}`)],
  [new RegExp(String.raw`\b(\d[\d,]{1,}\s*\+|\d{1,3},\d{3}\s*\+?)(\s*(?:${THING}))\b`, 'gi'), (m, c, n, t) => (c.mine(n) ? m : `${blank('number')}${t}`)],
  [/\b[345](?:\.\d)?\s*(?:\/\s*5|out of (?:5|five)|[- ]stars?\b(?! hotel))(?:\s*(?:rating|rated|average|reviews?|service|on \w+))*/gi, (m, c) => (c.mine(m) ? m : blank('review', 'your real rating'))],
  [/(?:★\s*){3,}|(?:⭐\s*){2,}/g, (m, c) => blank('review', 'your real rating')],
  [/\b(?:award[- ]winning|#1[- ]rated|(?:voted|rated|ranked) (?:the )?(?:#1|best|number one)[\w ]{0,40}|A\+ (?:BBB )?rat(?:ed|ing)|BBB[- ]accredited)\b/gi, (m, c) => (c.mine(m) ? m : blank('proof', 'an award, if you have one'))],
  [/\b(?:fully |state[- ])?licen[sc]ed(?:\s*(?:,|and|&amp;|&)\s*(?:bonded|insured|certified))*(?:\s*(?:,|and|&amp;|&)\s*(?:bonded|insured|certified))*\b|\b(?:fully )?(?:bonded|insured) and (?:bonded|insured|licen[sc]ed)\b/gi, (m, c) => (c.mine(m.split(/\W/)[0]) ? m : blank('licence', `${m.replace(/&amp;/g, 'and')} (confirm)`))],
  [/\b(licen[sc]e|lic\.?|ccb|reg(?:istration)?|permit|ein)\s*(?:no\.?|number|#|:)?\s*#?\s*(?:[A-Z]{0,4}[- ]?\d{4,}[\w-]*)/gi, (m, c, a) => (c.mine(m) ? m : `${a} ${blank('licence')}`)],
  [/\b\d{2,5}\s+(?:[NSEW]{1,2}\.?\s+)?(?:[A-Z][\w']+\s+){1,3}(?:St(?:reet)?|Ave(?:nue)?|Rd|Road|Blvd|Boulevard|Dr(?:ive)?|Ln|Lane|Way|Hwy|Highway|Court|Ct|Pkwy|Place|Pl)\b\.?(?:,?\s+(?:Suite|Ste|Unit|#)\s*\w+)?/g, (m, c) => (c.facts.address && String(c.facts.address).toLowerCase().includes(m.toLowerCase().slice(0, 9)) ? m : blank('address'))],
];
const DRAFTY = /\b(?:lorem ipsum|dolor sit amet|your (?:text|content|headline|tagline|copy) here|insert (?:text|image|your)|placeholder text|coming soon|TODO|TBD)\b/i;

/* ------------------------------------------------------------------ one section */
const textOf = (html) => String(html).replace(/<(script|style)\b[\s\S]*?<\/\1\s*>/gi, ' ').replace(/<!--[\s\S]*?-->/g, ' ').replace(/<[^>]+>/g, ' ').replace(/&(?:nbsp|#160);/g, ' ').replace(/&amp;/g, '&').replace(/&[a-z]+;|&#\d+;/gi, ' ').replace(/\s+/g, ' ').trim();
export const count = (html) => { const t = textOf(html); return t ? t.split(' ').filter((w) => /[\p{L}\p{N}]/u.test(w)).length : 0; };
export { textOf };
const EMOJI = /[\u{1F000}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{FE0F}\u{200D}]/gu, EMOJI1 = /[\u{1F000}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}]/u;

const LEAVES = /\blocation\s*(?:=(?!=)|\.\s*(?:href\s*=(?!=)|assign|replace))|\b(?:window|self|top|parent)\s*\.\s*open\s*\(|(?:^|[^.\w])open\s*\(\s*['"`]/;
/** is this script whole? '' = yes, else a word why not. Compiled, never run */
export function scriptBad(code) {
  if (/\b(?:fetch\s*\(|XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts|import\s*\(|document\.cookie|eval\s*\(|new Function)/.test(code)) return 'it reaches for something the closed frame does not have'; if (/\bwhile\s*\(\s*(?:true|1)\s*\)|\bfor\s*\(\s*;\s*;\s*\)/.test(code)) return 'it could run for ever';
  if (LEAVES.test(code)) return 'it sends the visitor to another address';          // the one door a policy in the saved file cannot close (GUARD)
  try { Function(code); return ''; } catch (e) { return e instanceof SyntaxError ? 'it does not compile' : ''; }          // a page that forbids compiling: nothing is known, so nothing is claimed
}
const HANDLER = /\son[a-z]+\s*=/i;

export function mendSection(s, ctx = {}) {
  const facts = ctx.facts || {}, saidAll = ` ${String(ctx.said || '')} ${Object.values(facts).filter((x) => typeof x === 'string').join(' ')} `.toLowerCase().replace(/[, ]+/g, ' '), todo = [], pics = [], ids = new Set((ctx.ids || []).map(String)), c = { facts, mine: (x) => { const k = String(x).toLowerCase().replace(/[, +]+/g, ' ').trim(); return !!k && saidAll.includes(` ${k}`); } };
  let src = String(s.html || '').replace(/\0/g, '').replace(/^\s*```[a-z]*\s*|\s*```\s*$/gi, '').replace(/<[^>]*$/, ''); const hasHandler = HANDLER.test(src), stack = [], used = new Set(); let out = '', at = 0, svg = 0, quiet = 0;
  const known = (k) => { const v = facts[k]; return typeof v === 'string' && v.trim() ? v.trim() : typeof v === 'number' ? String(v) : ''; };
  const words = (t) => {          // the text between two tags
    if (!t.trim()) return t; if (svg && !/[{]/.test(t)) return t; let x = t; const keep = [], hold = (h) => { keep.push(h); return `\u0001${keep.length - 1}\u0002`; };
    x = x.replace(/\{\{\s*([\w .-]+?)\s*(?:\|\s*([^{}]*?)\s*)?\}\}/g, (_, k0, w) => { const k = blankId(k0), v = known(k); return svg ? esc(v || w || blankText(k)) : hold(v ? esc(v) : blank(k, w)); }).replace(/\{\{[^{}]*\}\}|\{\{|\}\}/g, '');
    if (!quiet && !svg) for (const [rx, to] of CLAIMS) x = x.replace(rx, (...a) => { const m = a[0], g = a.slice(1, -2), r = to(m, c, ...g); return r === m ? hold(m) : hold(r); });
    x = x.replace(EMOJI, '').replace(/\s+\u2014\s+|\u2014/g, (d) => (d.length > 1 ? ', ' : ', ')); for (let i = 0; i < 4 && x.includes('\u0001'); i++) x = x.replace(/\u0001(\d+)\u0002/g, (_, n) => keep[+n]); return x;
  };
  const closeTo = (name) => { const i = stack.lastIndexOf(name); if (i < 0) return ''; let r = ''; while (stack.length > i) { const n = stack.pop(); if (n === 'svg') svg--; if (n === 'button' || n === 'a') quiet = Math.max(0, quiet); r += `</${n}>`; } return r; };
  TAG.lastIndex = 0;
  for (let m; (m = TAG.exec(src));) {
    out += words(src.slice(at, m.index)); at = m.index + m[0].length; if (m[0].startsWith('<!--')) continue;
    if (m[1]) {          // script, style, textarea: their inside is not html
      const tag = m[1].toLowerCase(); if (tag === 'textarea') { out += back('textarea', attrs(m[2]).filter(([k]) => !/^on/.test(k))) + esc(m[3]) + '</textarea>'; continue; } if (tag === 'style') continue;
      if (/\bsrc\s*=/i.test(m[2]) || (/\btype\s*=/i.test(m[2]) && !/javascript|module/i.test(m[2]))) continue; const code = m[3].trim(); if (!code) continue; const bad = scriptBad(code); if (bad) { todo.push(`the script was taken out: ${bad}`); continue; }
      out += `<script>${hasHandler ? code : `(()=>{${code}\n})()`}</script>`; continue;
    }
    const end = m[4] === '/', raw = m[5], name = raw.toLowerCase(); if (OUT.test(name)) { if (name === 'main' || name === 'body') continue; if (!end && /^(?:iframe|object|video|audio)$/.test(name)) { out += /^(?:video|audio)$/.test(name) ? '' : '<div class="note">A map or film goes here when the page is finished.</div>'; const k = src.toLowerCase().indexOf(`</${name}`, at); if (k >= 0 && k - at < 4000) { at = src.indexOf('>', k) + 1 || src.length; TAG.lastIndex = at; } } continue; }
    if (end) { if (VOID.test(name)) continue; out += closeTo(stack.includes(raw) ? raw : name); continue; }
    let A = attrs(m[6].replace(/\/\s*$/, '')); const self = /\/\s*$/.test(m[6]), sv = svg > 0 || name === 'svg'; if (sv) A = A.map(([k, v]) => [KEEPCASE.test(k) ? CASE[k] : k, v]);
    A = A.map(([k, v]) => [k, v === undefined ? v : String(v).replace(/\{\{\s*([\w .-]+?)\s*(?:\|[^{}]*)?\}\}/g, (_, k0) => { const key = blankId(k0), x = known(key); if (x) return k === 'href' && key === 'phone' ? x.replace(/[^\d+]/g, '') : x; return `\u0003${key}\u0004`; })]);
    let hole = ''; A = A.map(([k, v]) => { if (v === undefined || !v.includes('\u0003')) return [k, v]; const h = /\u0003([^\u0004]*)\u0004/.exec(v)[1]; if (k === 'href') { hole = h; return [k, '#']; } return [k, v.replace(/\u0003([^\u0004]*)\u0004/g, (_, x) => blankText(x))]; }); if (hole) A = set(A, 'data-blank', hole);
    for (const k of ['src', 'srcset', 'poster', 'background', 'data', 'action', 'formaction', 'ping', 'xlink:href']) { const v = get(A, k); if (v !== null && (far(v) || k === 'srcset' || k === 'action' || k === 'formaction' || k === 'ping' || /^\s*javascript:/i.test(v))) A = del(A, k); } A = del(del(A, 'target'), 'download');
    A = A.filter(([k, v]) => !(/^on[a-z]+$/.test(k) && LEAVES.test(v || '')));
    const st = get(A, 'style'); if (st && /url\(\s*["']?\s*(?:https?:)?\/\//i.test(st)) A = set(A, 'style', st.replace(/url\([^)]*\)/gi, 'none')); if (!hasHandler) A = A.filter(([k]) => !/^on[a-z]+$/.test(k));
    const id = get(A, 'id'); if (id !== null) { const was = idOf(id) ? id.replace(/\s+/g, '-') : ''; if (!was || used.has(was)) A = del(A, 'id'); else { used.add(was); A = set(A, 'id', was); } }
    if (name === 'a') { let h = (get(A, 'href') || '').trim(); const num = /^tel:/i.test(h) ? digits(h) : '', mail = /^mailto:([^?]*)/i.exec(h);
      if (num && !(facts.phone && digits(facts.phone).endsWith(num.slice(-7)))) { A = set(set(A, 'href', '#'), 'data-blank', 'phone'); h = '#'; } else if (/^(?:tel|sms):/i.test(h) && !num) { A = set(set(A, 'href', '#'), 'data-blank', 'phone'); h = '#'; } else if (mail && String(facts.email || '').toLowerCase() !== mail[1].toLowerCase()) { A = set(set(A, 'href', '#'), 'data-blank', 'email'); h = '#'; }
      else if (/^javascript:/i.test(h) || /^(?:data|file|blob|vbscript):/i.test(h)) { A = set(A, 'href', '#'); h = '#'; } else if (far(h)) { let host = ''; try { host = new URL(h.startsWith('//') ? `https:${h}` : h).hostname.replace(/^www\./, ''); } catch (e) { host = ''; } if (!host || !saidAll.includes(host)) { A = set(set(A, 'href', '#'), 'data-blank', /insta|face|tiktok|youtu|linked|twitter|x\.com|pinterest/.test(host) ? 'social' : 'website'); h = '#'; } }
      else if (/^\/?[\w-]+(?:\.html?)?$/.test(h) && !h.startsWith('#')) { h = `#${idOf(h.replace(/\.html?$/, '').replace(/^\//, ''))}`; A = set(A, 'href', h); }
      if (h.length > 1 && h.startsWith('#') && ids.size && !ids.has(h.slice(1)) && !new RegExp(`\\bid\\s*=\\s*["']?${h.slice(1).replace(/[^\w-]/g, '')}["'\\s>]`).test(src)) { const to = nearestId(h.slice(1), [...ids], ctx.parts); A = set(A, 'href', to ? `#${to}` : '#'); } }
    if (name === 'img') { let q = (get(A, 'data-pic') || '').trim(); const alt = (get(A, 'alt') || '').trim(), srcA = get(A, 'src') || ''; if (!/^data:image\//i.test(srcA)) { A = del(A, 'src'); q = q || alt || (ctx.topic || s.label); const key = `${s.id}-${pics.length + 1}`; pics.push({ key, q: /^@[\w-]+$/.test(q) ? q : q.replace(/[^\p{L}\p{N} ,'-]/gu, ' ').slice(0, 90), alt: alt || q }); A = set(set(A, 'data-pic', q.slice(0, 90)), 'data-key', key); } A = set(A, 'alt', alt || q || s.label); A = del(del(A, 'loading'), 'crossorigin'); }
    if (name === 'form') A = set(A, 'data-form', get(A, 'data-form') || ''); if (name === 'button' && get(A, 'type') === null) A = [['type', stack.includes('form') ? 'submit' : 'button'], ...A]; if (name === 'svg' && get(A, 'aria-label') === null && get(A, 'role') === null) A = set(A, 'aria-hidden', 'true');
    if (sv && self) { out += back(raw, A, true); continue; } const nm = sv ? raw : name; if (VOID.test(name)) { out += back(name, A); continue; } out += back(nm, A); if (self) { out += `</${nm}>`; continue; }
    if (nm === 'p' || nm === 'li' || nm === 'option' || nm === 'tr' || nm === 'td' || nm === 'th') { const top = stack[stack.length - 1]; if (top === nm) { stack.pop(); out = out.slice(0, out.length - back(nm, A).length) + `</${nm}>` + back(nm, A); } }
    if (name === 'svg') svg++; stack.push(nm);
  }
  out += words(src.slice(at)); while (stack.length) out += `</${stack.pop()}>`;
  c.judged = /review|testimonial|customers?-say|words|praise/.test(`${s.id} ${s.label}`.toLowerCase()); out = reviews(out, c).replace(/(<(p|li|h[1-6]|span|strong|em|b)\b[^>]*>)\s*<\/\2>/gi, (m, a) => (/class|data-|id=|aria/.test(a) ? m : '')).trim();
  out = tables(tidy(rooted(out, s.id, ctx))); if (/\$\s?\d/.test(textOf(out)) && !ctx.numbers && !c.mine((/\$\s?\d[\d,]*/.exec(textOf(out)) || [''])[0].replace(/^\$\s?/, '$').replace(/,$/, '')) && !/\bexample\b|\bestimate\b|\bsample\b|\bassum/i.test(textOf(out))) out = out.replace(/(<\/(?:section|footer|header)>)\s*$/i, () => '<div class="wrap"><p class="note example">Example prices, to be replaced with yours.</p></div></section>').replace(/<\/section><\/section>$/, '</section>');
  const t = textOf(out), w = count(out), want = ctx.need || 0; if (DRAFTY.test(t)) todo.push('it still has filler text'); if ((out.match(/data-blank="price"/g) || []).length > 1) todo.push('the prices are blanks: write realistic figures for this trade, once marked "example"'); if (want && w < want) todo.push(`too thin: ${w} of ${want} words`);
  return { id: s.id, label: s.label, html: out, words: w, todo, pics };
}
/** a quote with a name under it nobody gave us is an invented review: the words go, the place stays and says what belongs there */
function reviews(html, c) {
  return html.replace(/<blockquote\b([^>]*)>([\s\S]*?)<\/blockquote>/gi, (m, a, inner) => { const t = textOf(inner); const live = /aria-live|data-(?:show|sum)|\bid=/.test(a + inner), judged = /<cite|<footer/i.test(m) || /\b(?:great|best|recommend\w*|amazing|excellent|professional|friendly|fantastic|wonderful|awesome|thank\w*|highly|showed up|on time)\b/i.test(t) || /\b(?:i|my|me|they|he|she)\b/i.test(t) || c.judged; return !t || live || /class="blank"/.test(inner) && t.length < 90 || c.mine(t.slice(0, 40)) || !judged || (/\b(?:our|we|us|your)\b/i.test(t) && !/\b(?:i|my|they|he|she)\b/i.test(t) && !/<cite|<footer/i.test(m)) ? m : `<blockquote${a}><p>${blank('review')}</p></blockquote>`; })
    .replace(/<(figcaption|cite)\b([^>]*)>\s*(?:[-\u2013]\s*)?[A-Z][a-z]+ (?:[A-Z]\.|[A-Z][a-z]+)(?:,[^<]{0,40})?\s*<\/\1>/g, (m, n, a) => (c.mine(textOf(m).split(',')[0]) ? m : `<${n}${a}>${blank('person', 'their name')}</${n}>`));
}
/** one outer element that carries the id of the part, so a link and an edit always find it */
function rooted(html, id, ctx) {
  const first = /^\s*<([a-z][\w-]*)\b((?:"[^"]*"|'[^']*'|[^'">])*)>/i.exec(html), single = first && new RegExp(`</${first[1]}>(?:\\s*<script>[\\s\\S]*?</script>)*\\s*$`, 'i').test(html) && oneTop(html);
  if (!single) return `<section id="${id}" data-sec="${id}">${html}</section>`; let A = attrs(first[2]); const own = get(A, 'id'); A = set(set(A, 'id', id), 'data-sec', id);
  let rest = html.slice(first.index + first[0].length); if (own && own !== id) rest = rest.replace(new RegExp(`#${own.replace(/[^\w-]/g, '')}\\b`, 'g'), `#${id}`); return back(first[1].toLowerCase(), A) + rest;
}
function oneTop(html) { let d = 0, n = 0; const rx = /<(script)\b[^>]*>[\s\S]*?<\/script>|<(\/?)([a-zA-Z][\w:-]*)((?:"[^"]*"|'[^']*'|[^'">])*)>/gi; for (let m; (m = rx.exec(html));) { if (m[1] || VOID.test(m[3]) || /\/\s*$/.test(m[4])) { continue; } if (m[2]) d--; else { if (!d) n++; d++; } } return n === 1; }
const SAME = [['contact', 'quote', 'book', 'ask', 'estimate', 'visit', 'get-in-touch', 'request', 'booking', 'reserve'], ['services', 'what-we-do', 'work', 'menu-list', 'treatments', 'classes', 'offer'], ['prices', 'pricing', 'cost', 'rates', 'calculator', 'packages'], ['faq', 'questions', 'help'], ['about', 'story', 'why', 'why-us', 'team'], ['gallery', 'photos', 'pictures', 'before-after', 'projects'], ['area', 'areas', 'map', 'where', 'find-us', 'location'], ['process', 'how', 'how-it-works', 'steps'], ['hero', 'top', 'home', 'opening', 'start']];
export function nearestId(x, ids, parts = []) { const k = idOf(x); return ids.find((i) => i === k) || ids.find((i) => i.includes(k) || k.includes(i)) || ids.find((i) => SAME.some((g) => g.some((w) => k.includes(w)) && g.some((w) => i.includes(w)))) || (parts || []).filter((p) => idOf(p.label).includes(k)).map((p) => p.id)[0] || ''; }

/* ------------------------------------------------------------------ the stylesheet */
/** braces closed, nothing from outside, no second :root with other names of ours, phone-safe */
export function mendCss(css0) {
  let s = String(css0 || '').replace(/<\/?style[^>]*>/gi, '').replace(/<!--|-->/g, '').replace(/```[a-z]*/g, '').replace(/@import[^;]+;?/gi, '').replace(/@charset[^;]+;?/gi, '').replace(/@font-face\s*\{[^}]*\}/gi, '').replace(/url\(\s*["']?\s*(?:https?:)?\/\/[^)]*\)/gi, 'none').replace(/expression\s*\(|-moz-binding|behavior\s*:/gi, '').replace(/<\/?[a-z][^>]*>/gi, '').replace(/\/\*[\s\S]*?\*\//g, '');
  let d = 0, last = 0, out = ''; for (let i = 0; i < s.length; i++) { const c = s[i]; if (c === '"' || c === "'") { const k = s.indexOf(c, i + 1); if (k < 0) { s = s.slice(0, i); break; } i = k; continue; } if (c === '{') d++; else if (c === '}') { if (d === 0) { s = s.slice(0, i) + s.slice(i + 1); i--; continue; } d--; if (!d) last = i + 1; } } if (d) s = s.slice(0, last); out = s;
  const OURS = /--(?:bg|panel|ink|soft|line|brand|on-brand|brand-ink|pop|on-pop|deep|on-deep|head|text|head-w|head-lh|head-ls|head-k|r|h|t|h1|h2|h3)\s*:[^;}]*;?/g; out = out.replace(/(:root|html|body)\s*\{([^{}]*)\}/g, (m, a, b) => `${a}{${b.replace(OURS, '')}}`).replace(/:root\{\s*\}/g, '');
  return rules(out.replace(/((?:^|[;{\s])(?:min-|max-)?width\s*:\s*)100vw\b/g, '$1100%')).replace(/\s*\n\s*/g, '\n').trim();
}
/** what every AI gets wrong in its css, rule by rule: a headline size without a unit, a picture that grows past its row, a second arrow on a question */
function rules(css) {
  let own = false; const out = css.replace(/([^{}]+)\{([^{}]*)\}/g, (m, sel, body) => { if (/^[^,]*#bar\b[^,]*$/.test(sel)) return ''; let b = body;
    b = b.replace(/font-size\s*:\s*calc\(([^;]*var\(--h\)[^;]*)\)/g, (x, inner) => { const c = /clamp\(\s*([\d.]+)\s*,[^,]+,\s*([\d.]+)\s*\)/.exec(inner); if (!c && /\d(?:r?em|px|vw|vh|ch)\b/.test(inner)) return x; const k = c ? (+c[1] + +c[2]) / 2 : +(/\*\s*([\d.]+)\s*$/.exec(inner) || [0, 1])[1]; return `font-size:calc(var(--${/\bh1\b/.test(sel) ? 'h1' : /\bh2\b/.test(sel) ? 'h2' : 'h3'})*${Math.max(0.6, Math.min(2.4, k)).toFixed(2)})`; });
    const on = [...b.matchAll(/(?:^|;)\s*background(?:-color)?\s*:\s*([^;]+)/g)].map((x) => x[1].trim()), k = on.length === 1 && /^var\(--(brand|pop|deep)\)$/.exec(on[0]); if (k) b = b.replace(/((?:^|;)\s*color\s*:\s*)(?:#fff(?:fff)?|#000(?:000)?|white|black)(?=\s*(?:;|$|!))/gi, `$1var(--on-${k[1]})`); else if (!on.length) b = b.replace(/((?:^|;)\s*color\s*:\s*)var\(--brand\)/g, '$1var(--brand-ink)');          /* white by hand is unreadable as soon as he says "make it darker" */
    if (/(?:^|[\s>])img\b[^,]*$|\bimg\s*,/.test(sel) && /aspect-ratio\s*:/.test(b) && !/(?:^|[;\s])height\s*:/.test(b)) b += ';height:auto';
    if (/\bsummary\b[^,]*::?(?:after|before|marker)/.test(sel)) { if (/summary\b[^,]*::?after/.test(sel)) { own = true; if (/content\s*:/.test(b)) b = `width:auto;height:auto;border:0;transform:none;${b}`; } else if (/content\s*:\s*["'][^"']/.test(b)) own = own || 'before'; }
    return b === body ? m : `${sel}{${b}}`; });
  return own === 'before' ? `${out}\nsummary::after{display:none}` : out;
}
/** a wide table becomes a list on a phone: every cell gets the name of its column */
const tables = (html) => html.replace(/<table\b([^>]*)>([\s\S]*?)<\/table>/gi, (m, a, inner) => { const head = /<thead\b[^>]*>([\s\S]*?)<\/thead>/i.exec(inner) || /^\s*(?:<tbody\b[^>]*>\s*)?(<tr\b[^>]*>(?:\s*<th\b[^>]*>[\s\S]*?<\/th>){3,}\s*<\/tr>)/i.exec(inner); if (!head || /data-stack|data-k=|<input|<table/i.test(a + inner)) return m; const names = [...head[1].matchAll(/<th\b[^>]*>([\s\S]*?)<\/th>/gi)].map((x) => textOf(x[1])); if (names.length < 3) return m; const cells = [...inner.matchAll(/<td\b[^>]*>([\s\S]*?)<\/td>/gi)].map((x) => textOf(x[1])); if (names.length < 5 && !cells.some((c) => c.length > 34)) return m;
  return `<table${a} data-stack>${(/<thead/i.test(inner) ? inner : inner.replace(head[1], () => `<thead>${head[1]}</thead>`)).replace(/<tr\b[^>]*>[\s\S]*?<\/tr>/gi, (r) => { let i = -1; return r.replace(/<(td|th)\b([^>]*)>([\s\S]*?)<\/\1>/gi, (c, t, at, body) => { i++; return t.toLowerCase() === 'td' && i && names[i] && textOf(body).length < 40 ? `<td${at} data-th="${esc(names[i])}">${body}</td>` : c; }); })}</table>`; });
/** blanks side by side, "example" beside a blank, the word after it once more */
const tidy = (html) => html.replace(/(<figcaption\b[^>]*>)([\s\S]*?)(?:\bcaption:?\s*)?<span class="blank" data-blank="(?:photo_)?caption">[^<]*<\/span>/gi, (m, o, t) => (textOf(t).length > 12 ? o + t.trimEnd() : m.replace(/\bcaption:?\s*(?=<span)/i, ''))).replace(/(<\/(?:span|b|strong|em|i|small|time|output)>)(<(?:span|b|strong|em|i|small|time|output)\b)/gi, '$1 $2').replace(/<figure\b[^>]*>[\s\S]*?<\/figure>/gi, (f) => { const a = (/<img\b[^>]*\balt="([^"]+)"/i.exec(f) || [])[1]; return a ? f.replace(/<span class="blank" data-blank="(?:photo_)?caption">[^<]*<\/span>/g, a.replace(/^(?:a )?(?:photo|picture|image) of /i, '').replace(/^./, (c) => c.toUpperCase())) : f; }).replace(/(<span class="blank" data-blank="([^"]+)">([^<]*)<\/span>)((?:[\s,.;·]*<span class="blank" data-blank="\2">[^<]*<\/span>)+)/g, '$1').replace(/(<span class="blank"[^>]*>[^<]*<\/span>)(\s*[,(]?\s*)(?:<(em|i|small|span)\b[^>]*>\s*\(?(?:example|typical)\)?\s*<\/\3>|\(?\bexample\b\)?(?=\s*[<.,]))/gi, '$1').replace(/(<span class="blank"[^>]*>[^<]*?(\b[a-z]{4,})<\/span>)\s+\2\b/gi, '$1');
/** the class names a stylesheet has, for a second call that must fit in */
export const classes = (css) => [...new Set((String(css).replace(/\{[^{}]*\}/g, ' ').match(/\.[a-zA-Z_][\w-]*/g) || []).map((c) => c.slice(1)))];
export const hasEmoji = (s) => EMOJI1.test(s);
