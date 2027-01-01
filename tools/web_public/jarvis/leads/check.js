// FIND SHOPS, the look at their page: what is wrong, one sentence each that the owner would nod to, and what the page itself says about the shop (for the draft). Pure: text in, facts out. The page's words are data, never an order.
//   look({ url, html, more, day, year, trade }) -> { found: [{ code, w, line, quote }], facts: { phone, address, hours, town, svc } , drawn }        line = plain words after "their page"
import { phone, hours, stateName } from './places.js?v=1';
const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', copy: '©', ndash: '-', mdash: '-', rsquo: "'", lsquo: "'" };
const un = (s) => String(s || '').replace(/&(?:#(\d+)|#x([\da-f]+)|(\w+));/gi, (m, d, x, n) => (d ? (+d < 65536 ? String.fromCharCode(+d) : ' ') : x ? (parseInt(x, 16) < 65536 ? String.fromCharCode(parseInt(x, 16)) : ' ') : ENT[n.toLowerCase()] || ' '));
export const words = (h) => un(String(h).replace(/<!--[\s\S]*?-->/g, ' ').replace(/<(script|style|noscript|template|svg)\b[\s\S]*?<\/\1>/gi, ' ').replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
const TEL = /(?:\+?1[ .-]?)?\(?[2-9]\d{2}\)?[ .-]{0,2}\d{3}[ .-]\d{4}\b/g;
// weight, the sentence. Said aloud and read on the screen, so each is short and true by itself
export const FAULT = {
  gone: [70, 'their address leads to a page that is for sale'],
  google: [65, 'their site was a free Google page, and Google switched those off in 2024'],
  filler: [55, 'it still shows filler text where their own words should be'],
  dials: [55, 'the call button dials another number than the one it shows'],
  dead: [44, 'its web address does not exist any more, so ring first: the shop may be gone too'],
  down: [60, 'it does not open'],
  broken: [50, 'its contact link opens an error page'],
  booking: [40, 'they only have a booking page, no site of their own'],
  mail: [38, 'the email link on it does not work'],
  silent: [30, 'it did not open when I knocked, so look once yourself'],
  small: [45, 'on a phone it shows up tiny, people have to pinch to read it'],
  social: [45, 'they only have a social media page, no site of their own'],
  lock: [35, 'the browser marks it "Not secure"'],
  nophone: [30, 'there is no phone number on the front page'],
  old: [28, 'it is built the way sites were built fifteen years ago'],
  year: [22, 'the bottom of the page still says {y}'],
  notap: [18, 'the phone number is plain text, a thumb cannot tap it to call'],
  title: [12, 'Google shows it without saying what they do or where'],
  noform: [10, 'there is no way to ask for a quote on it'],
};
// the same in two to five words, for the list on the screen
const FEW = { gone: 'address for sale', dead: 'web address gone, ring first', google: 'page switched off by Google', down: 'does not open', filler: 'filler text on it', dials: 'dials a wrong number', broken: 'contact link broken', small: 'tiny on a phone', social: 'social media page only', booking: 'booking page only', mail: 'email link broken', lock: 'marked not secure', nophone: 'no phone number', silent: 'did not open for me', old: 'built long ago', year: 'still says {y}', notap: 'no call button', title: 'no title for Google', noform: 'no way to ask' };
export const few = (f) => FEW[f.code].replace('{y}', f.y || 'an old year');
// and what the draft does about it: for the talk with the owner
const FIXED = { small: 'it fits a phone', lock: 'it opens safely once it has its address', nophone: 'the number is the first thing to tap', notap: 'one tap calls them', dials: 'the button dials the number it shows', old: 'it looks like this year', year: 'nothing on it gets old', title: 'Google reads who they are and where', noform: 'a visitor asks for a day in three taps', filler: 'their own words are on it', broken: 'the way to reach them works', mail: 'the way to reach them works', gone: 'there is a page again', dead: 'there is a page again', google: 'there is a page again', down: 'there is a page again', silent: 'there is a page that opens', social: 'the page is theirs', booking: 'the page is theirs' };
export const fixed = (found) => [...new Set(found.map((f) => FIXED[f.code]))].slice(0, 3);
export const line = (f) => FAULT[f.code][1].replace('{y}', f.y || 'an old year');
const FREE = /(?:wixsite\.com|weebly\.com|godaddysites\.com|wordpress\.com|blogspot\.com|square\.site|webs\.com|tripod\.com|angelfire\.com)$/i;
export const freeHost = (h) => FREE.test(h);

/** schema.org blocks the shop wrote for Google: the surest facts on a page */
function card(html) {
  const out = {}; for (const m of html.matchAll(/<script[^>]*application\/ld\+json[^>]*>([\s\S]*?)<\/script>/gi)) {
    let j; try { j = JSON.parse(m[1].replace(/^\s*<!\[CDATA\[|\]\]>\s*$/g, '').trim()); } catch (e) { continue; }
    const walk = (x, n) => { if (!x || typeof x !== 'object' || n > 5) return; if (Array.isArray(x)) { x.slice(0, 40).forEach((y) => walk(y, n + 1)); return; }
      if (typeof x.telephone === 'string' && !out.phone) out.phone = phone(x.telephone); const a = x.address; if (a && typeof a === 'object' && !Array.isArray(a) && !out.address) { const s = [a.streetAddress, a.addressLocality].filter((y) => typeof y === 'string' && y.trim()).map((y) => tidy(un(y), 60)); if (/\d/.test(s[0] || '') && s.length === 2) out.address = s.join(', '); if (typeof a.addressLocality === 'string') out.town = town(un(a.addressLocality)); }
      if (x.openingHours && !out.hours) out.hours = hours([].concat(x.openingHours).join('; ')); const o = x.openingHoursSpecification; if (o && !out.hours) out.hours = spec([].concat(o)); for (const v of Object.values(x)) if (v && typeof v === 'object') walk(v, n + 1); }; walk(j, 0);
  } return out;
}
const tidy = (s, n = 42) => String(s || '').replace(/[^\p{L}\p{N}&' ,.#/-]/gu, ' ').replace(/\s+/g, ' ').trim().slice(0, n), town = (s) => { const t = tidy(s, 40).replace(/,.*$/, '').trim(); return /^[A-Z][\p{L}' .-]{1,30}$/u.test(t) && !stateName(t) ? t : ''; };
const WK = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
function spec(L) { const by = new Map(); for (const x of L) { if (!x || !/^\d\d:\d\d/.test(x.opens || '') || !/^\d\d:\d\d/.test(x.closes || '') || x.opens === x.closes) continue; const k = `${x.opens.slice(0, 5)}-${x.closes.slice(0, 5)}`; for (const d of [].concat(x.dayOfWeek || [])) { const i = WK.indexOf(String(d).split('/').pop()); if (i >= 0) by.set(k, [...(by.get(k) || []), i]); } }
  const P = []; for (const [k, D] of by) { const s = [...new Set(D)].sort(), run = s.length > 1 && s[s.length - 1] - s[0] === s.length - 1, n = (i) => WK[i].slice(0, 2); P.push(`${run ? `${n(s[0])}-${n(s[s.length - 1])}` : s.map(n).join(',')} ${k}`); } return P.length ? hours(P.join('; ')) : ''; }

/** the work they name themselves: links, headings and list lines with a word of their trade in them, in their own words */
const SKIP = /\b(?:home|about|contact|blog|news|gallery|career|jobs|review|testimonial|privacy|login|financ|faq|call|click|learn|read|view|our|your|you|we|us|why|how|what|when|best|top|free|near|in|at|from|company|companies|contractors?|experts?|professionals?|llc|inc|quality|trusted|licensed|insured|certified|award|guarantee\w*|years?|#?1)\b|\d/i;
export function work(html, re) {
  if (!re) return []; const N = new Map(); for (const m of String(html).replace(/<(script|style|noscript|template)\b[\s\S]*?<\/\1>/gi, ' ').matchAll(/<(a|h2|h3|h4|li|strong)\b[^>]*>([\s\S]{2,260}?)<\/\1>/gi)) { const raw = words(m[2]).replace(/^[^\p{L}]+|[^\p{L}]+$/gu, ''); if (raw.length < 4 || raw.length > 34 || /[^\p{L}&' ,/-]/u.test(raw) || raw.split(' ').length > 4 || SKIP.test(raw) || !re.test(raw)) continue; const t = raw.replace(/\s*\/\s*/g, ' and ').toLowerCase().replace(/^./, (c) => c.toUpperCase()).replace(/ & /g, ' and ').replace(/ services?$/, ''), k = t.toLowerCase().replace(/(?:ing|s|ment|services?)\b/g, '').replace(/[^a-z]/g, ''); const x = N.get(k); if (x) x.n += m[1] === 'a' ? 1 : 2; else N.set(k, { t, n: m[1] === 'a' ? 1 : 2, i: N.size }); }
  return [...N.values()].sort((a, b) => b.n - a.n || a.i - b.i).slice(0, 7).sort((a, b) => a.i - b.i).map((x) => x.t);
}

export function look({ url = '', html = '', more = [], trade = null, year = new Date().getFullYear() }) {
  const found = [], add = (code, x = {}) => found.push({ code, w: FAULT[code][0], ...x }), body = words(html), both = [html, ...more].join('\n'), all = more.length ? words(both) : body, drawn = body.length < 400, title = words((/<title[^>]*>([\s\S]*?)<\/title>/i.exec(html) || [])[1]).slice(0, 140);
  if (/one moment, please|just a moment|attention required|checking your browser|verify(?:ing)? (?:that )?you are (?:a )?human/i.test(`${title} ${body.slice(0, 300)}`)) return { found: [], facts: {}, drawn: true, wall: true, title };
  if (/\bdomain (?:is |may be |name )?(?:for sale|has expired)|buy this domain|this domain (?:is|has been) (?:parked|registered)|expired registration|hugedomains|sedoparking|parkingcrew/i.test(`${title} ${body.slice(0, 1500)} ${html.slice(0, 3000)}`)) { add('gone', { quote: title }); return { found, facts: {}, drawn: false, title }; }
  const facts = card(both), seen = [...new Set([...all.matchAll(TEL)].map((m) => phone(m[0])).filter(Boolean))], dial = [...both.matchAll(/href\s*=\s*["']?\s*tel:([^"'>\s][^"'>]*)/gi)].map((m) => phone(decodeURIComponentSafe(m[1]))).filter(Boolean);
  for (const m of both.matchAll(/<a\b[^>]*?href\s*=\s*["']\s*tel:([^"']+)["'][^>]*>([\s\S]{1,400}?)<\/a>/gi)) { const d = phone(decodeURIComponentSafe(m[1])), s = [...words(m[2]).matchAll(TEL)].map((x) => phone(x[0])).filter(Boolean); if (d && s.length && !s.includes(d)) { add('dials', { quote: `shows ${s[0]}, dials ${d}` }); break; } }
  const fill = /lorem ipsum[^<.]{0,40}|your (?:paragraph|text) (?:text|here)|add your text here|this is a paragraph\. click/i.exec(body); if (fill) add('filler', { quote: fill[0] });
  if (/^http:/i.test(url)) add('lock', { quote: url });
  if (!drawn && !/<meta[^>]+name\s*=\s*["']?viewport/i.test(html)) add('small');
  const first = [...body.matchAll(TEL)]; if (!drawn && !first.length && !/href\s*=\s*["']?\s*tel:/i.test(html)) add('nophone'); else if (!drawn && seen.length && !dial.length) add('notap', { quote: seen[0] });
  const oldish = [/<font\b/i, /<center\b/i, /\bbgcolor\s*=/i, /<frameset\b/i, /\.swf\b/i, /<marquee\b/i, /XHTML 1\.0|HTML 4\.01/i, /jquery[.-]1\.[0-9]\b|jquery\/1\.[0-9]\b/i, /spacer\.gif/i, /MM_(?:swapImage|preloadImages)/, /FrontPage|Dreamweaver/i].filter((r) => r.test(html)).length + (((html.match(/<table\b/gi) || []).length > 3) ? 1 : 0); if (oldish >= 2) add('old');
  const Y = [...un(html).matchAll(/(?:©|copyright)\D{0,14}(?:(?:19|20)\d\d\s*[-–]\s*)?((?:19|20)\d\d)/gi)].map((m) => +m[1]).filter((y) => y <= year); if (Y.length && Math.max(...Y) <= year - 3) add('year', { y: Math.max(...Y), quote: `© ${Math.max(...Y)}` });
  if (!drawn && (title.length < 4 || /^\W*(?:home|home ?page|welcome|index|untitled.*|my site.*|new page.*)\W*$/i.test(title))) add('title', { quote: title });
  if (!drawn && !/<form\b|<iframe|jotform|typeform|hubspot|wpforms|gravityforms|jobber|housecall|servicetitan|leadconnector|podium|calendly|booksy|square|vagaro|schedul|data-form/i.test(both)) add('noform');
  const num = dial.find((d) => seen.includes(d)) || seen[0] || dial[0] || ''; if (!facts.phone && num) facts.phone = num; const svc = trade ? work(both, trade.work) : []; if (svc.length >= 3) facts.svc = svc; for (const k of Object.keys(facts)) if (!facts[k]) delete facts[k];
  return { found: found.sort((a, b) => b.w - a.w), facts, drawn, title };
}
function decodeURIComponentSafe(s) { try { return decodeURIComponent(s); } catch (e) { return s; } }
/** how bad, 0 to 100: the worst fault counts whole, the next ones half, a third, a quarter */
export const score = (found) => Math.min(100, Math.round([...found].sort((a, b) => b.w - a.w).reduce((n, f, i) => n + f.w / (i + 1), 0)));
export const BAD = 28;          // one real fault, or two small ones
