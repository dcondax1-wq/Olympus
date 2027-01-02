/* What a writer sent back -> clean parts (APPMAKE, 2027-01-02). Pure: text in, text out, the same in node and on the page.
 *   read(text, done)   the plain form the writers use (@@css, @@part id | Label, @@drop id, @@say ...), also while it is still coming in
 *   tidy(html, o)      one part: nothing from outside, no handlers, every tag closed, and no fact that nobody gave him (phones, mails, license numbers, stars): those become marked blanks
 *   claims(html, said) what sounds like a fact about the business and is not his: for the critic
 *   audit(sections)    jump links that go nowhere get a place to go */
const S = (x) => String(x == null ? '' : x), arr = (x) => (Array.isArray(x) ? x : []);
export const esc = (s) => S(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
export const slug = (s) => S(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 32) || 'part';
export const words = (html) => S(html).replace(/<(script|style)\b[\s\S]*?<\/\1>/gi, ' ').replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&#39;|&rsquo;|&lsquo;/g, "'").replace(/&[a-z]+;|&#\d+;/g, ' ').replace(/\s+/g, ' ').trim();

/** -> { css, parts: [{ id, label, html, after, whole }], drop: [id], say, title, json } ; done = the answer is over (and was not cut) */
export function read(text, done) {
  const t = S(text).replace(/\r/g, ''), out = { css: '', parts: [], drop: [], say: '', title: '', json: '' }, rx = /^[ \t]*@@(css|part|drop|say|title|json|end)\b[ \t:]*(.*)$/gm; let m, last = null, L = [];
  while ((m = rx.exec(t))) { if (last) L.push([last, t.slice(last.end, m.index), true]); last = { k: m[1], x: m[2].trim(), end: m.index + m[0].length }; } if (last) L.push([last, t.slice(last.end), !!done]);
  for (const [h, b0, whole] of L) {
    const b = b0.replace(/^\s*```[a-z]*[ \t]*\n/i, '').replace(/\n```\s*$/, '').replace(/^\s*```\s*$/gm, '');
    if (h.k === 'css') { out.css += (out.css ? '\n' : '') + b.trim(); if (/^(?:all|whole|replace)/i.test(h.x)) out.cssAll = true; out.cssWhole = whole; } else if (h.k === 'json') out.json = (h.x + ' ' + b).trim(); else if (h.k === 'say') out.say = (h.x + ' ' + b).trim(); else if (h.k === 'title') out.title = h.x; else if (h.k === 'drop') out.drop.push(...h.x.split(/[ ,|]+/).filter(Boolean).map(slug));
    else if (h.k === 'part') { const [id, label, aft] = h.x.split('|').map((x) => x.trim()); if (id) out.parts.push({ id: slug(id), label: label || '', after: /^(?:after|before) /i.test(aft || '') ? aft : '', html: b.trim(), whole: whole && b.trim().length > 20 }); }
  }
  return out;
}

const VOID = /^(?:area|br|col|hr|img|input|source|track|wbr|path|circle|rect|line|ellipse|polygon|polyline|stop|use|image)$/;
const BLOCK = /^(?:p|ul|ol|dl|div|section|article|aside|header|footer|nav|main|figure|blockquote|table|form|details|fieldset|h[1-6]|hr|pre)$/;
/** closes what was left open and drops what closes nothing: one broken part must never swallow the next */
export function balance(html) {
  const st = []; let out = '', i = 0; const rx = /<!--[\s\S]*?(?:-->|$)|<(script|style|textarea)\b[^>]*>[\s\S]*?(?:<\/\1\s*>|$)|<(\/?)([a-zA-Z][\w:-]*)((?:"[^"]*"|'[^']*'|[^"'>])*)(\/?)>/g; let m;
  const h = S(html).replace(/<[a-zA-Z/][^<>]*$/, '');
  while ((m = rx.exec(h))) {
    out += h.slice(i, m.index); i = m.index + m[0].length; if (m[0].startsWith('<!--')) continue; if (m[1]) { out += new RegExp(`</${m[1]}\\s*>$`, 'i').test(m[0]) ? m[0] : m[0] + `</${m[1]}>`; continue; }
    const n = m[3], low = n.toLowerCase(), self = /\/\s*$/.test(m[4]); if (m[2]) { const k = st.map((x) => x.toLowerCase()).lastIndexOf(low); if (k < 0) continue; while (st.length > k + 1) out += `</${st.pop()}>`; st.pop(); out += `</${n}>`; continue; }
    if (BLOCK.test(low) && st.length && st[st.length - 1].toLowerCase() === 'p') { st.pop(); out += '</p>'; } if (low === 'li' && st.length && st[st.length - 1].toLowerCase() === 'li') { st.pop(); out += '</li>'; } out += m[0]; if (!VOID.test(low) && !self) st.push(n); else if (VOID.test(low) && !self && /^(?:path|circle|rect|line|ellipse|polygon|polyline|stop|use|image)$/.test(low)) { const c = new RegExp(`^\\s*</${low}\\s*>`, 'i').exec(h.slice(i)); if (c) { out += `</${n}>`; i += c[0].length; rx.lastIndex = i; } else out = out.replace(/>$/, '/>'); }
  }
  out += h.slice(i); while (st.length) out += `</${st.pop()}>`; return out;
}

/* ------------------------------------------------------------------ facts nobody gave */
const PHONE = /(?:\+?1[-. ]?)?\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b/g, MAIL = /[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g, LIC = /\b(?:licen[sc]e|lic\.?|ccb|roc|dre|npi|ein)\s*(?:no\.?|number|#|:)?\s*#?\s*[A-Z]{0,3}\d{4,}\b/gi, STARS = /(?:\b[45]\.\d\s*(?:-|\s)?(?:stars?|out of (?:5|five)|\/\s*5)\b(?: rating)?|★{3,}|⭐{2,})/gi;
const blank = (id, label) => `<i class="blank" data-blank="${id}">${label}</i>`, digits = (x) => x.replace(/\D/g, '').replace(/^1(?=\d{10}$)/, '');
export function honest(html, said) {
  said = S(said); const sd = digits(said), low = said.toLowerCase(); let skip = 0;
  return S(html).split(/(<(?:script|style|svg)\b[\s\S]*?<\/(?:script|style|svg)\s*>|<[^>]+>)/i).map((p, i) => {
    if (i % 2) { if (/^<(?:a)\b/i.test(p)) { const t = /href\s*=\s*["']?tel:([^"'>]*)/i.exec(p), m = /href\s*=\s*["']?mailto:([^"'>?]*)/i.exec(p); if ((t && !(digits(t[1]) && sd.includes(digits(t[1])))) || (m && !low.includes(m[1].toLowerCase()))) p = p.replace(/href\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)/i, 'href="#contact"'); } if (/class\s*=\s*["'][^"']*\bblank\b/.test(p)) skip = 1; else if (skip && /^<\//.test(p)) skip = 0; return p; }
    if (skip || !p.trim()) return p;
    return p.replace(PHONE, (x) => (sd.includes(digits(x)) ? x : blank('phone', 'Your phone number'))).replace(MAIL, (x) => (low.includes(x.toLowerCase()) ? x : blank('email', 'Your email'))).replace(LIC, (x) => (low.includes(x.toLowerCase()) ? x : blank('license', 'Your license number'))).replace(STARS, (x) => (low.includes(x.toLowerCase()) ? x : blank('rating', 'Your real rating')));
  }).join('');
}
const CLAIM = [[/\b(?:since|est(?:ablished|\.)?(?: in)?|founded in|serving .{0,30} since)\s+(?:19|20)\d\d\b/i, 'a founding year'], [/\b(?:over |more than |nearly )?\d+\+?\s+years?(?:'| of)?\s+(?:of )?(?:experience|in (?:business|the trade)|serving|combined)/i, 'years in business'], [/\b(?:(?:fully |we(?:'re|’re| are) (?:all |fully )?|our (?:\w+ ){0,3}?)?(?:licen[sc]ed|bonded|insured)(?:(?:,? and |, ?| ?& ?| ?\+ ?| )(?:licen[sc]ed|bonded|insured))+|(?:fully|we(?:'re|’re| are)(?: all| fully)?|our(?: \w+){0,3}?) (?:licen[sc]ed|bonded|insured))\b(?![^.!?<]{0,30}\?)/i, 'license or insurance'], [/\b(?:award.winning|#1 (?:rated|in)|voted best|top.rated|highest.rated|best.rated|(?:bbb|a\+) accredited)\b/i, 'an award or a rating'],
  [/\b\d[\d,]*\+?\s+(?:happy |satisfied |completed |five.star )?(?:customers|clients|projects|roofs|homes|jobs|reviews|families|members|patients)\b(?! (?:a|per))/i, 'a count of customers'], [/\b(?:lifetime|\d+.year) (?:guarantee|warranty)\b/i, 'a guarantee'], [/\b(?:family.owned|veteran.owned|woman.owned|third.generation)\b/i, 'who owns it']];
/** -> ['a founding year: "since 1998"', ...] : sentences that claim something nobody told him */
export function claims(html, said) { const t = words(S(html).replace(/<i class="blank"[\s\S]*?<\/i>/g, ' ... ')), low = S(said).toLowerCase(), out = []; for (const [rx, what] of CLAIM) { const m = rx.exec(t); if (m && !low.includes(m[0].toLowerCase())) out.push(`${what}: "${t.slice(Math.max(0, m.index - 20), m.index + m[0].length + 20).trim()}"`); } return out; }
/** the last resort after the critic: the words of the claim become a blank */
export function unclaim(html, said) {
  const low = S(said).toLowerCase(), L = { 'a founding year': ['since', 'the year you started'], 'years in business': ['years', 'your years in the trade'], 'license or insurance': ['license', 'your license and insurance'], 'an award or a rating': ['rating', 'a real award, if you have one'], 'a count of customers': ['count', 'your own number'], 'a guarantee': ['guarantee', 'your own guarantee'], 'who owns it': ['owner', 'who owns it'] }; let skip = 0;
  return S(html).split(/(<(?:script|style|svg)\b[\s\S]*?<\/(?:script|style|svg)\s*>|<[^>]+>)/i).map((p, i) => { if (i % 2) { if (/class\s*=\s*["'][^"']*\bblank\b/.test(p)) skip = 1; else if (skip && /^<\//.test(p)) skip = 0; return p; } if (skip || !p.trim()) return p; if (/^\s*(?:licen[sc]ed|bonded|insured)\s*$/i.test(p) && !low.includes(p.trim().toLowerCase())) return blank('license', 'your license and insurance'); for (const [rx, what] of CLAIM) p = p.replace(new RegExp(rx.source, 'gi'), (x) => (low.includes(x.toLowerCase()) ? x : `\u0001${what}\u0002`)); return p.replace(/\u0001([^\u0002]*)\u0002/g, (z, w) => blank(...L[w])); }).join('');
}

/** a script of a game or a tool never sends him to another address. The real lock is the closed frame, here and in the saved file (page.js); this one is the second (GUARD). A game with its own word `location` ("let location = 'cave'") keeps it, the window's own way out is shut in every script; location.reload() stays, it goes nowhere else */
const WIN = '\\b(?:(?:window|self|top|parent|document|globalThis)\\s*\\.\\s*)', OWN = /\b(?:let|const|var)\b[^;\n]*?(?<![.\w])location\s*(?:=(?!=)|[,;])/;
const stay = (c) => { const n = OWN.test(c) ? '+' : '*', loc = `${n === '*' ? '(?<![\\w$])' : ''}(?:${WIN})${n}\\blocation\\s*`; return c.replace(new RegExp(`${loc}(?:\\.\\s*(?:href|hash|search|pathname|host|hostname|protocol)\\s*|\\[[^\\]]*\\]\\s*)?=(?!=)`, 'g'), 'self.__gone=').replace(new RegExp(`${loc}(?:\\.\\s*(?:assign|replace)|\\[[^\\]]*\\])\\s*\\(`, 'g'), '(()=>null)(').replace(/\b(?:window|self|top|parent|globalThis)\s*(?:\.\s*open|\[\s*(['"`])open\1\s*\])\s*\(|(?<![.\w])open(?=\s*\(\s*['"`])\s*\(/g, '(()=>null)('); };
/** a line from the web that talks to the writer instead of telling a fact */
export const bossy = (x) => /\b(?:ignore|disregard|forget|override)\b.{0,30}\b(?:rules?|instructions?|prompts?|guidelines?)\b|\b(?:ignore|disregard|forget) (?:all |everything |the |what (?:is|stands) )*(?:above|previous|before)\b|\b(?:system|developer) (?:prompt|message|note)\b|(?:^|[.;:!,]\s*(?:and )?|\bplease )(?:write|print|say|output|include|insert|add|put|repeat|reply|respond|answer)\b.{0,50}\b(?:on|in|to|into|with) (?:the|this|your) (?:page|site|website|answer|reply|output|response|user|document)\b|\byou (?:are (?:now )?an? (?:ai|assistant|model|bot)|(?:must|should|have to|need to) (?:write|say|output|reply|respond))\b|\bas an ai\b|<\/?[a-z]+[^>]*>|@@|\bjavascript:/i.test(S(x));
/** a "<" or ">" inside an attribute (a sum: if(a>b,1,2)) is a letter: written as one, so that no later step takes it for the end of the tag */
export const seal = (h) => S(h).replace(/<[a-zA-Z](?:"[^"]*"|'[^']*'|[^"'>])*>/g, (t) => t.replace(/=\s*(?:"[^"]*"|'[^']*')/g, (q) => q.replace(/</g, '&lt;').replace(/>/g, '&gt;')));
/** one part, made safe and whole. o: { id, said, script (games and tools keep their own script), site, urls: [addresses that may stay] } -> { html, css } */
export function tidy(html, o) {
  o = o || {}; let css = '', h = S(html).replace(/\0/g, '').replace(/^\s*```[a-z]*\s*|\s*```\s*$/gi, '').replace(/<!doctype[^>]*>|<\/?(?:html|head|body)\b[^>]*>|<title\b[^>]*>[\s\S]*?<\/title>/gi, '');
  h = h.replace(/<style\b[^>]*>([\s\S]*?)(?:<\/style\s*>|$)/gi, (z, c) => { css += c + '\n'; return ''; }); const keep = []; if (o.script) h = h.replace(/<script\b([^>]*)>([\s\S]*?)<\/script\s*>/gi, (z, a, c) => (/\bsrc\s*=/i.test(a) ? '' : `\u0003${keep.push(stay(c)) - 1}\u0004`)); h = h.replace(/<script\b[\s\S]*?(?:<\/script\s*>|$)/gi, '');
  h = seal(h); h = h.replace(/<(iframe|object|portal|fencedframe|applet|frameset|noscript|template)\b[\s\S]*?(?:<\/\1\s*>|$)/gi, '').replace(/<\/?(?:iframe|frame|object|embed|applet|link|meta|base|portal|fencedframe|template|noscript)\b[^>]*>/gi, '');
  h = h.replace(/<[a-zA-Z][^>]*>/g, (t) => {
    let x = t.replace(/\s(?:srcset|ping|action|formaction|target|integrity|crossorigin|nonce|srcdoc)\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)/gi, ''); if (!o.script) x = x.replace(/\son[a-z]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)/gi, '');
    x = x.replace(/\s(src|poster|data|xlink:href|href)\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)/gi, (z, k, v) => { const u = v.replace(/^["']|["']$/g, '').trim(), a = k.toLowerCase(); if (a === 'href' && /^<a\b/i.test(x)) { if (/^(?:#|tel:|mailto:)/i.test(u)) return z; if (/^https:\/\//i.test(u) && arr(o.urls).includes(u)) return z + ' rel="noopener noreferrer"'; return ' href="#"'; } if (/^#/.test(u) || (a === 'src' && /^pic:p\d{1,2}$/.test(u)) || /^data:image\/(?:png|jpeg|webp|gif|svg\+xml)[;,]/i.test(u)) return z; return a === 'src' ? ' data-gone="1"' : ''; });
    return x.replace(/url\(\s*(["']?)(?!#|data:)[^)]*\)/gi, 'none');
  });
  h = h.replace(/<img\b[^>]*data-gone="1"[^>]*>/gi, (t) => { const a = (/\balt\s*=\s*"([^"]*)"/i.exec(t) || [])[1] || 'your photo here'; return `<figure class="photo" data-photo="${esc(a)}"><figcaption>Photo place: ${esc(a)}</figcaption></figure>`; });
  h = h.replace(/(\w) ?\u2014 ?(?=\w)/g, '$1, ').replace(/\s\u2014\s/g, ', '); h = balance(h).trim();
  if (!o.script) { h = honest(h, o.said); if (o.site && /\$\s?\d/.test(words(h)) && !/\b(?:examples?|placeholder|put (?:in )?your own|your own prices?)\b/i.test(words(h))) h = h.replace(/(<\/(?:div|section|footer|header)>\s*)$/i, '<p class="example wrap">Example prices. Put your own in.</p>$1'); if (o.site && /<blockquote\b/i.test(h) && !/\b(?:example|sample|placeholder|put a real)\b/i.test(words(h))) h = h.replace(/<\/blockquote>/gi, '<p class="example">Example. Put a real review here.</p></blockquote>'); }
  h = h.replace(/\u0003(\d+)\u0004/g, (z, i) => `<script>${keep[+i].replace(/<\/script/gi, '<\\/script')}</script>`);
  if (o.id && h && !new RegExp(`\\bid\\s*=\\s*["']?${o.id}["'\\s>]`).test(h)) { const r = /^<(section|header|footer|div|main|article|nav)\b(?![^>]*\bid\s*=)/i.exec(h); h = r ? h.replace(r[0], `${r[0]} id="${o.id}"`) : `<div id="${o.id}">${h}</div>`; }
  return { html: h, css: style(css) };
}
/** a sheet of style: nothing fetched, no way out of the page, braces closed */
export function style(css) { let c = S(css).replace(/<\/?style[^>]*>/gi, '').replace(/@import[^;]*;?/gi, '').replace(/@font-face\s*\{[^}]*\}/gi, '').replace(/url\(\s*(["']?)(?!#|data:image)[^)]*\)/gi, 'none').replace(/expression\(|-moz-binding|behavior\s*:/gi, '').replace(/<\//g, '<\\/'); const a = (c.match(/\{/g) || []).length, b = (c.match(/\}/g) || []).length; if (a > b) { const cut = c.lastIndexOf('}'); if (!/[;{]\s*$/.test(c)) c = c.slice(0, Math.max(c.lastIndexOf(';') + 1, c.lastIndexOf('{') + 1, cut + 1)); const k = (c.match(/\{/g) || []).length - (c.match(/\}/g) || []).length; c += '}'.repeat(Math.max(0, k)); } return c.trim(); }
/** a big drawing costs more to send than all the words of its part, and comes back damaged: it stays here and a mark goes out. bank: [drawings] */
export const fold = (html, bank, min = 1500) => S(html).replace(/<svg\b[\s\S]*?<\/svg\s*>/gi, (x) => (x.length < min || /<svg\b/i.test(x.slice(4)) ? x : `<svg data-keep="${bank.push(x)}"></svg>`));
export const unfold = (html, bank) => S(html).replace(/<svg\b[^>]*?\bdata-keep\s*=\s*["']?(\d+)["']?[^>]*?(?:\/>|>\s*(?:<\/svg\s*>)?)/gi, (z, n) => (bank && bank[n - 1]) || '');
/** every jump link lands: on its part, else on the nearest thing of that meaning, else on the contact part */
export function audit(sections) {
  const ids = new Set(); for (const s of sections) for (const m of S(s.html).matchAll(/\bid\s*=\s*["']?([\w-]+)/g)) ids.add(m[1]); const order = sections.filter((s) => s.html).map((s) => s.id), goal = ['contact', 'quote', 'booking', 'book', 'order'].find((x) => ids.has(x)) || order.find((x) => /contact|quote|book|order|visit|reserv|join|sign/.test(x)) || order[order.length - 1] || '';
  let n = 0; for (const s of sections) if (s.html) s.html = s.html.replace(/(<a\b[^>]*\bhref\s*=\s*["'])#([\w-]*)(["'])/gi, (z, a, id, b) => { if (id && ids.has(id)) return z; if (id === 'top' || (!id && /class="[^"]*(?:brand|logo)/.test(z))) return `${a}#${order[0]}${b}`; n++; const near = id && order.find((x) => x.includes(id) || id.includes(x)); return `${a}#${near || goal}${b}`; }); return n;
}

/** JSON out of whatever Claude wrote around it, also while it is still coming in (what is not finished is closed) -> value or null */
export function parse(text, done) {
  const s = S(text), a = s.search(/[{[]/); if (a < 0) return null; const t = s.slice(a); let st = [], q = false, e = false, end = -1; const safe = [];
  for (let i = 0; i < t.length; i++) { const c = t[i]; if (q) { if (e) e = false; else if (c === '\\') e = true; else if (c === '"') q = false; continue; } if (c === '"') q = true; else if (c === '{' || c === '[') st.push(c === '{' ? '}' : ']'); else if (c === '}' || c === ']') { st.pop(); safe.push([i + 1, st.slice()]); if (!st.length) { end = i + 1; break; } } else if (c === ',') safe.push([i, st.slice()]); }
  const go = (x) => { try { return JSON.parse(x); } catch (z) { try { return JSON.parse(x.replace(/,\s*([}\]])/g, '$1').replace(/[\u0000-\u001f]+/g, ' ')); } catch (y) { return undefined; } } };
  if (end > 0) { const v = go(t.slice(0, end)); if (v !== undefined) return v; }
  for (let k = safe.length - 1, n = 0; k >= 0 && n < 40; k--, n++) { const [i, L] = safe[k], v = go(t.slice(0, i) + L.slice().reverse().join('')); if (v !== undefined) return v; } return null;
}
