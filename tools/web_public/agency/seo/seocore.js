/* SEO SERVICE ENGINE (a-seo, 2026-12-26). Pure functions, no DOM, no network: the page (seo.js), the command line (agency/seo_run.mjs) and the
   test use this one file, so a score on the phone and in a client's folder is the same number.
     audit(html, biz)      -> {score, groups, checks[]}  every check has the proof found in the page and the fix in plain words
     fixPage(html, biz)    -> {html, done[]}             a corrected COPY; audit it again for the "after" (measured, never promised)
     searches(biz) / pagePlan(biz) / schemaFor(biz) / profileText(biz) / compare(a, b) / reportHtml({...})
   The score is this tool's own count of checks passed, weighted. It is not a Google number and nothing here promises a ranking. */
import { TRADES, TRADE_WORDS, PROFILE } from './seodata.js?v=1';
import { ANSWERS } from './seoanswers.js?v=1';

/* ------------------------------------------------------------------ small helpers */
export const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', copy: '©', ndash: '–', mdash: '—', rsquo: '’', lsquo: '‘', middot: '·', hellip: '…', reg: '®', trade: '™', eacute: 'é', bull: '•' };
const cp = (n) => { try { return n > 0 && n <= 0x10ffff ? String.fromCodePoint(n) : ''; } catch (e) { return ''; } };
export const decode = (s) => String(s).replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, e) => (e[0] === '#' ? cp(/^#x/i.test(e) ? parseInt(e.slice(2), 16) : +e.slice(1)) : ENT[e.toLowerCase()] || m));
const squash = (s) => decode(s).replace(/\s+/g, ' ').trim();
const digits = (s) => String(s || '').replace(/\D/g, '').replace(/^1(?=\d{10}$)/, '');
export const slug = (s) => String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/['’]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const has = (hay, needle) => { const n = String(needle || '').toLowerCase().trim(); if (!n) return false; return new RegExp('(^|[^a-z0-9])' + n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![a-z0-9])').test(String(hay).toLowerCase()); };
const cut = (s, n) => (s.length <= n ? s : s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…');

/* ------------------------------------------------------------------ reading a page */
const RAW = new Set(['script', 'style', 'textarea', 'title', 'noscript', 'template']);
const HIDE = new Set(['script', 'style', 'template']);
const KEEP = new Set(['h1', 'h2', 'h3', 'h4', 'a', 'button', 'title']);
function attrsOf(s) {
  const o = {}, re = /([^\s"'<>\/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?/g; let m;
  while ((m = re.exec(s))) { const k = m[1].toLowerCase(); if (!(k in o)) o[k] = decode(m[2] ?? m[3] ?? m[4] ?? ''); }
  return o;
}
export function read(html) {
  const src = String(html || ''), nodes = [], open = []; let text = '', i = 0;
  const nameRe = /<(\/?)([a-zA-Z][a-zA-Z0-9:-]*)/y;
  const close = (from) => { for (let k = from; k < src.length; k++) { const c = src[k]; if (c === '>') return k; if (c === '"' || c === "'") { const q = src.indexOf(c, k + 1); if (q < 0) return src.indexOf('>', k); k = q; } } return -1; };   // each part of the page is read once
  const say = (t) => { if (!t) return; text += t; for (const n of open.slice(-12)) n.text += t; };
  while (i < src.length) {
    const lt = src.indexOf('<', i);
    if (lt < 0) { say(src.slice(i)); break; }
    say(src.slice(i, lt));
    if (src.startsWith('<!--', lt)) { const e = src.indexOf('-->', lt + 4); i = e < 0 ? src.length : e + 3; continue; }
    if (src[lt + 1] === '!' || src[lt + 1] === '?') { const e = src.indexOf('>', lt); i = e < 0 ? src.length : e + 1; continue; }
    nameRe.lastIndex = lt; const m = nameRe.exec(src), gt0 = m ? close(nameRe.lastIndex) : -1;
    if (m && gt0 < 0) break;   // the page stops inside a tag: nothing after it is shown, as in a browser
    if (!m) { say('<'); i = lt + 1; continue; }
    const tag = m[2].toLowerCase(), end = gt0 + 1; m[3] = src.slice(lt + m[0].length, gt0);
    if (m[1]) { for (let k = open.length - 1; k >= 0; k--) if (open[k].tag === tag) { open[k].end = end; open[k].inner = lt; open.splice(k, 1); break; } say(' '); i = end; continue; }
    const n = { tag, a: attrsOf(m[3]), start: lt, open: end, end, text: '' }; nodes.push(n); i = end;
    if (RAW.has(tag) && !/\/\s*$/.test(m[3])) {
      const e = src.slice(end).search(new RegExp('</' + tag + '\\s*>', 'i')), stop = e < 0 ? src.length : end + e;
      n.text = src.slice(end, stop); n.inner = stop; const gt = src.indexOf('>', stop); i = n.end = gt < 0 ? src.length : gt + 1;
      if (!HIDE.has(tag) && tag !== 'title' && tag !== 'noscript') say(n.text);
      continue;
    }
    if (KEEP.has(tag)) open.push(n);
    if (/^(p|div|li|br|td|tr|h[1-6]|section|address|dd|dt|option)$/.test(tag)) say(' ');
    if (tag === 'img' && n.a.alt) for (const o of open) o.text += ' ' + n.a.alt;
  }
  const all = (t) => nodes.filter((n) => n.tag === t);
  const meta = (k) => { const n = nodes.find((x) => x.tag === 'meta' && ((x.a.name || x.a.property || '').toLowerCase() === k)); return n ? squash(n.a.content || '') : ''; };
  const ld = [], broken = [];
  for (const s of all('script')) if (/ld\+json/i.test(s.a.type || '')) { try { flat(JSON.parse(s.text.trim()), ld); } catch (e) { broken.push(e.message); } }
  const t = nodes.find((n) => n.tag === 'title');
  return { src, nodes, all, meta, ld, broken, title: t ? squash(t.text) : '', text: squash(text), bytes: new TextEncoder().encode(src).length };
}
function flat(v, out) { if (Array.isArray(v)) v.forEach((x) => flat(x, out)); else if (v && typeof v === 'object') { if (v['@graph']) flat(v['@graph'], out); if (v['@type']) out.push(v); } }
const typesOf = (n) => [].concat(n['@type'] || []);

/* a page in another language: the English checks cannot judge its words, so the score is not shown as a verdict and nothing English is put in for the language */
const EN = new Set('the and of to in for is we our you your a with on at or are be from that this by us call home contact'.split(' '));
export function foreign(p) {
  const lang = (p.all('html')[0]?.a.lang || '').trim(); if (lang && !/^en\b/i.test(lang)) return true;
  const t = p.text.slice(0, 2e4), letters = (t.match(/\p{L}/gu) || []).length, other = (t.match(/[^\p{Script=Latin}\P{L}]/gu) || []).length; if (letters > 5 && other / letters > .3) return true;
  const w = t.toLowerCase().match(/\p{L}+/gu) || []; return w.length >= 40 && w.filter((k) => EN.has(k)).length / w.length < .05;
}
/* what a saved client file may bring back: ticks, dates and real numbers only, each one checked */
export function cleanState(o) {
  if (!o || typeof o !== 'object') return {}; const day = (d) => (/^\d{4}-\d\d-\d\d$/.test(d) ? d : ''), num = (v) => { const n = Number(v); return isFinite(n) && n >= 0 ? n : 0; }, out = {}, obj = (v) => (v && typeof v === 'object' && !Array.isArray(v) ? v : {}), ids = PROFILE.flatMap((g) => g.items.map((i) => i[0]));
  out.ticks = Object.fromEntries(ids.filter((i) => day(obj(o.ticks)[i])).map((i) => [i, o.ticks[i]])); out.built = Object.fromEntries(Object.entries(obj(o.built)).filter(([k, v]) => /^[a-z0-9-]{1,80}$/.test(k) && day(v)).slice(0, 60));
  out.numbers = Object.fromEntries(['calls', 'dirs', 'visits', 'shown', 'leads'].flatMap((k) => [k + '0', k + '1']).filter((k) => typeof obj(o.numbers)[k] === 'number').map((k) => [k, num(o.numbers[k])]));
  for (const k of ['beforeWhen', 'afterWhen']) if (day(o[k])) out[k] = o[k];
  if (Array.isArray(o.history)) out.history = o.history.filter((h) => h && day(h.d)).map((h) => ({ d: h.d, s: Math.min(100, num(h.s)) })).slice(-24);
  if (Array.isArray(o.console)) out.console = o.console.filter((r) => r && typeof r.q === 'string' && r.q).slice(0, 300).map((r) => ({ q: r.q.slice(0, 200), seen: num(r.seen), clicks: num(r.clicks), pos: num(r.pos) }));
  return out;
}

/* ------------------------------------------------------------------ the business (the agency's one intake file, or the page's form) */
export function biz(x) {
  const raw = x && typeof x === 'object' ? x : {}; x = {}; for (const k of Object.keys(raw)) x[k] = /^(string|number|boolean)$/.test(typeof raw[k]) || Array.isArray(raw[k]) ? raw[k] : '';   // only words and lists count: anything else in a file is left out
  for (const k of ['name', 'town', 'city', 'state', 'phone', 'email', 'address', 'zip', 'domain', 'hours', 'tagline', 'about', 'profile']) if (Array.isArray(x[k])) x[k] = '';
  const trade = Object.hasOwn(TRADES, String(x.trade)) ? String(x.trade) : 'plumber', T = TRADES[trade];
  const list = (v) => (Array.isArray(v) ? v : String(v || '').split(/[\n,;]+/)).map((s) => (Array.isArray(s) ? s[0] : s && typeof s === 'object' ? s.name : s)).map((s) => (/^(string|number)$/.test(typeof s) ? String(s).trim() : '')).filter(Boolean);
  let town = String(x.town || x.city || '').trim(), state = String(x.state || '').trim();
  const m = /^(.*?),\s*([A-Za-z]{2})\b/.exec(town); if (m) { town = m[1]; state = state || m[2]; }
  return { sample: !!x.sample, name: String(x.name || '').trim() || 'The business', trade, T, phone: String(x.phone || '').trim(), email: String(x.email || '').trim(), address: String(x.address || '').trim(), town, state: state.toUpperCase(),
    zip: String(x.zip || '').trim(), domain: String(x.domain || '').trim().replace(/^https?:\/\//i, '').replace(/\/.*$/, ''), hours: String(x.hours || '').trim(), tagline: String(x.tagline || '').trim(), about: String(x.about || '').trim(),
    services: list(x.services), blurbs: Object.fromEntries((Array.isArray(x.services) ? x.services : []).filter((s) => s && typeof s === 'object' && (s[1] || s.text)).map((s) => [String(s[0] || s.name).trim(), String(s[1] || s.text).trim()])), areas: list(x.areas).filter((a) => a.toLowerCase() !== town.toLowerCase()), profile: String(x.profile || '').trim() };
}
const place = (b) => [b.town, b.state].filter(Boolean).join(', ');
const site = (b) => (b.domain ? 'https://' + b.domain + '/' : '');

/* their services in their words, matched to the trade's searches; when they gave none, the trade's usual list (marked) */
export function servicesOf(b) {
  const usual = b.T.s.map(([name, sl, q, urgent, ask]) => ({ name, slug: sl, q, urgent, ask, theirs: false }));
  if (!b.services.length) return usual;
  const words = (s) => slug(s).split('-').filter((w) => w.length > 2).map((w) => w.replace(/(ings?|s)$/, ''));
  const used = new Set();
  return b.services.map((name) => {
    const w = words(name); let best = null, n = 0;
    for (const u of usual) { if (used.has(u.slug)) continue; const p = new Set(words([u.name, ...u.q].join(' '))), k = w.filter((z) => p.has(z)).length + (w.length && slug(u.name) === slug(name) ? 5 : 0); if (k > n) { n = k; best = u; } }
    if (best && n >= Math.max(1, Math.ceil(w.length / 2))) { used.add(best.slug); return { ...best, name, slug: best.slug, theirs: true }; }
    return { name, slug: slug(name), q: [name.toLowerCase()], urgent: 0, ask: [], theirs: true };
  });
}

/* ------------------------------------------------------------------ opening hours: "Mo-Fr 07:00-17:00; Sa 08:00-12:00; Su off" */
const D2 = ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su'], DN = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const hm = (s) => { const m = /^(\d{1,2})(?::?(\d{2}))?$/.exec(s); return m && +m[1] <= 24 && +(m[2] || 0) < 60 ? m[1].padStart(2, '0') + ':' + (m[2] || '00') : null; };
export function hoursOf(str) {
  const out = [], bad = [];
  if (/^\s*24\/7\s*$/.test(str || '')) return { rows: [{ days: DN.slice(), opens: '00:00', closes: '23:59' }], bad };
  for (const part of String(str || '').split(/[;\n]+/).map((s) => s.trim()).filter(Boolean)) {
    const m = /^((?:Mo|Tu|We|Th|Fr|Sa|Su)[a-z]*(?:\s*[-–,]\s*(?:Mo|Tu|We|Th|Fr|Sa|Su)[a-z]*)*)\s+(.*)$/i.exec(part); if (!m) { bad.push(part); continue; }
    const days = new Set(); for (const g of m[1].split(',')) { const [a, z] = g.split(/[-–]/).map((d) => D2.findIndex((x) => x.toLowerCase() === d.trim().slice(0, 2).toLowerCase())); for (let i = a, k = 0; k < 7; i = (i + 1) % 7, k++) { days.add(i); if (z == null || i === z) break; } }
    if (/off|closed/i.test(m[2])) continue;
    for (const span of m[2].split(',')) { const [o, c] = span.split(/[-–]/).map((t) => hm((t || '').trim())); if (o && c) out.push({ days: [...days].sort((p, q) => p - q).map((d) => DN[d]), opens: o, closes: c }); else bad.push(part); }
  }
  return { rows: out, bad };
}
const clock = (t) => { let [h, m] = t.split(':').map(Number); if (t === '23:59' || t === '00:00' || h === 24) return 'midnight'; if (t === '12:00') return 'noon'; const p = h < 12 ? 'am' : 'pm'; h = h % 12 || 12; return h + (m ? ':' + String(m).padStart(2, '0') : '') + ' ' + p; };
export const hoursText = (str) => hoursOf(str).rows.map((r) => (r.days.length === 7 ? 'Every day' : r.days.length > 2 && DN.indexOf(r.days.at(-1)) - DN.indexOf(r.days[0]) === r.days.length - 1 ? r.days[0] + ' to ' + r.days.at(-1) : r.days.join(', ')) + ' ' + clock(r.opens) + ' to ' + clock(r.closes));

/* ------------------------------------------------------------------ titles and descriptions that fit */
function fit(list, max) { return list.map((s) => s.replace(/\s+/g, ' ').trim()).find((s) => s.length <= max) || cut(list.at(-1), max); }
const main = (b) => cap(b.T.main[0]).replace(/^Hvac/, 'HVAC');
const trueLine = (b) => (b.tagline ? b.tagline.replace(/[.!]*$/, '.') : '');
export function homeTitle(b) { const t = place(b); return fit([`${main(b)} in ${t} | ${b.name}`, `${main(b)} in ${b.town} | ${b.name}`, `${main(b)}, ${b.town} | ${cut(b.name, 34)}`, `${b.name}, ${b.town}`], 60); }
export function homeDesc(b) {
  const s = servicesOf(b).slice(0, 3).map((x) => x.name.toLowerCase()), l = s.length > 1 ? s.slice(0, -1).join(', ') + ' and ' + s.at(-1) : s[0] || '', call = b.phone ? ` Call ${b.phone}.` : '';
  return fit([`${cap(l)} in ${place(b)}. ${trueLine(b)}${call}`, `${cap(l)} in ${b.town}. ${trueLine(b)}`, `${cap(l)} in ${b.town}.${call}`, `${b.name} in ${b.town}.${call}`], 155);
}

/* ------------------------------------------------------------------ the checks. ok = 1 pass, .5 half, 0 fail, null = does not apply */
export const GROUPS = [['found', 'Can Google read it'], ['local', 'Is it clearly local'], ['phone', 'Does it work on a phone'], ['trust', 'Does it answer questions'], ['share', 'Shared links and AI answers']];
export function audit(html, x) {
  const b = biz(x), p = read(html), C = [], low = p.src.toLowerCase(), body = p.text.slice(0, 3e5), N = (t) => p.all(t);
  const add = (id, g, w, ok, name, saw, fix, auto) => C.push({ id, g, w, ok: ok === true ? 1 : ok === false ? 0 : ok, name, saw, fix, auto: !!auto });
  const words = body ? body.split(' ').length : 0, h1 = N('h1').map((n) => squash(n.text)), h2 = N('h2').map((n) => squash(n.text)).filter(Boolean);
  const mainWords = TRADE_WORDS[b.trade], says = (s) => mainWords.some((w) => has(s, w)) || servicesOf(b).some((v) => has(s, v.q[0]) || has(s, v.name));
  const desc = p.meta('description'), robots = p.meta('robots') + ' ' + p.meta('googlebot'), t = p.title;
  const svc = servicesOf(b), named = svc.filter((v) => has(body, v.name) || v.q.some((q) => has(body, q)));
  /* found */
  add('noindex', 'found', 10, !/noindex|none/i.test(robots), 'Google is allowed to list it', /noindex|none/i.test(robots) ? 'The page tells Google to stay away: "' + robots.trim() + '"' : 'No block found in the page', 'Remove the "noindex" line on the live site.', 1);
  add('title', 'found', 5, t.length >= 10 ? (t.length <= 65 ? 1 : .5) : 0, 'Page title', t ? `"${cut(t, 90)}" (${t.length} letters)` : 'No title', t.length > 65 ? 'Shorten it to about 60 letters: the end is cut off in results.' : 'Write one: what you do, the town, the name.', 1);
  add('titletrade', 'found', 6, says(t), 'Title names the trade', says(t) ? 'The trade is in the title' : t ? 'It never says what the business does' : 'No title', `Start it with the trade: "${homeTitle(b)}"`, 1);
  add('desc', 'found', 4, desc ? (desc.length >= 50 && desc.length <= 170 ? 1 : .5) : 0, 'Description under the title', desc ? `${desc.length} letters: "${cut(desc, 110)}"` : 'None: Google picks a random line from the page', 'One or two sentences with the service, the town and the phone.', 1);
  add('h1', 'found', 5, h1.filter(Boolean).length === 1 ? (says(h1.find(Boolean)) ? 1 : .5) : 0, 'One clear headline', h1.filter(Boolean).length ? h1.filter(Boolean).slice(0, 2).map((s) => `"${cut(s, 70)}"`).join(' and ') + (h1.length > 1 ? ` (${h1.length} main headlines)` : '') : 'No main headline (h1)', `One headline that says it: "${main(b)} in ${b.town}".`);
  add('h2', 'found', 3, h2.length >= 3 ? 1 : h2.length ? .5 : 0, 'Sections have headings', h2.length ? h2.length + ' section headings' : 'No section headings', 'Give each part of the page a heading people would search for.');
  add('words', 'found', 5, words >= 250 ? 1 : words >= 120 ? .5 : 0, 'Enough to read', words + ' words on the page', 'Aim for 300 or more true words: services, area, how it works, questions.');
  add('js', 'found', 5, !(words < 40 && N('script').length > 2), 'The words are in the page itself', words < 40 && N('script').length > 2 ? 'Almost empty until scripts run. Save the page after it has loaded and check again.' : 'Text is there without scripts', 'Have the words in the page file, not only drawn by scripts.');
  add('canonical', 'found', 2, N('link').some((n) => /\bcanonical\b/i.test(n.a.rel || '') && n.a.href), 'One official address', N('link').some((n) => /\bcanonical\b/i.test(n.a.rel || '') && n.a.href) ? 'Canonical address set' : 'No canonical address', 'Add the canonical line so copies of the page do not compete.', b.domain ? 1 : 0);
  /* local */
  const townT = has(t, b.town), tel = N('a').filter((n) => /^\s*tel:/i.test(n.a.href || '')), phoneSeen = digits(b.phone) ? digits(body).includes(digits(b.phone)) || tel.some((n) => digits(n.a.href).includes(digits(b.phone))) : /\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}/.test(body);
  add('towntitle', 'local', 6, townT, 'Town in the title', townT ? `"${b.town}" is in the title` : `"${b.town}" is not in the title`, `Add the town: "${homeTitle(b)}"`, 1);
  add('townbody', 'local', 4, has(body, b.town) ? (has(h1.join(' ') + ' ' + h2.join(' '), b.town) ? 1 : .5) : 0, 'Town in the words', has(body, b.town) ? (has(h1.join(' ') + ' ' + h2.join(' '), b.town) ? 'In a heading and the text' : 'In the text, not in a heading') : `The page never says ${b.town}`, `Say ${b.town} in the headline and once in the text.`);
  add('phone', 'local', 5, phoneSeen, 'Phone number on the page', phoneSeen ? 'Found' : b.phone ? `${b.phone} is not on the page` : 'No phone number found', 'Put the same number as on the Google profile at the top and bottom.');
  const street = b.address && has(body, b.address), zip = b.zip && has(body, b.zip), adrAny = /\b\d{1,5}\s+[A-Z][\w.]+(?:\s+[A-Z][\w.]+){0,3}\s+(?:St|Street|Ave|Avenue|Rd|Road|Dr|Drive|Blvd|Ln|Lane|Way|Pike|Hwy|Ct|Court|Pl)\b/.test(body) || N('address').length > 0;
  add('address', 'local', b.T.van ? 2 : 5, street || (adrAny && !b.address) ? 1 : adrAny || zip ? .5 : 0, 'Address', street ? 'Matches the intake' : adrAny || zip ? (b.address ? 'An address is there, but not written like the one in the client facts' : 'Found one: check it is right') : 'No address', b.T.van ? 'Show the address, or say "based in" and list the towns served.' : 'Show the full address, written the same as on the Google profile.');
  const hrs = N('meta').concat(N('time')).some((n) => /openinghours/i.test(n.a.itemprop || '')) || (/\bhours\b|\bopen\b/i.test(body) && (body.match(/\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*\b/gi) || []).length >= 2) || /\b24\/7\b/.test(body);
  add('hours', 'local', 4, hrs, 'Opening hours', hrs ? 'Found' : 'No opening hours people can see', 'List the hours; "are they open" is what people check first.');
  const map = /google\.[a-z.]+\/maps|maps\.google\.|maps\.app\.goo\.gl|goo\.gl\/maps|maps\.apple\.com|openstreetmap\.org|g\.page\//.test(low);
  add('map', 'local', 3, map, 'Map or directions', map ? 'Found' : 'No map or directions link', 'Add a "Directions" link that opens the map app.');
  const near = b.areas.filter((a) => has(body, a)); add('areas', 'local', 3, b.areas.length ? (near.length >= Math.min(3, b.areas.length) ? 1 : near.length ? .5 : 0) : null, 'Towns served', near.length ? 'Named: ' + near.join(', ') : 'No nearby towns named', 'Name the towns where you really work.');
  const LOCAL = new Set([...Object.values(TRADES).map((z) => z.schema), 'LocalBusiness', 'ProfessionalService', 'FoodEstablishment', 'Store', 'HealthClub', 'SportsActivityLocation', 'HomeAndConstructionBusiness', 'NailSalon', 'DaySpa', 'Attorney', 'MedicalClinic', 'BeautySalon', 'AutomotiveBusiness']);
  const node = p.ld.find((n) => typesOf(n).some((z) => LOCAL.has(z))), miss = node ? [['name', 'name'], ['telephone', 'phone'], ['address', 'address'], ['url', 'web address']].filter(([k]) => !node[k]).map((k) => k[1]).concat(node.openingHours || node.openingHoursSpecification ? [] : ['hours']) : [];
  add('schema', 'local', 7, node ? (miss.length ? .5 : 1) : 0, 'Business facts Google can read', node ? (miss.length ? 'Found, but missing: ' + miss.join(', ') : 'Complete: ' + typesOf(node).join(', ')) : p.broken.length ? 'There, but broken: Google cannot read it' : 'None found, so Google has to guess', 'Paste the ready block from the Pages tab.', 1);
  const stars = p.ld.some((n) => typesOf(n).some((z) => LOCAL.has(z)) && (n.aggregateRating || n.review));
  add('stars', 'local', 3, stars ? 0 : null, 'No star rating about themselves in the code', stars ? 'The code gives the business its own star rating' : '', 'Remove it: Google does not show star ratings a business gives itself.', 1);
  /* phone */
  const vp = p.meta('viewport'); add('viewport', 'phone', 8, /width\s*=\s*device-width/i.test(vp), 'Built for phones', /width\s*=\s*device-width/i.test(vp) ? 'Fits the phone screen' : 'Shows a tiny desktop page on a phone', 'Add the phone line, then check the layout on a real phone.', 1);
  const nz = /user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1(\.0*)?(\D|$)/i.test(vp); add('zoom', 'phone', 2, vp ? !nz : null, 'People can zoom in', nz ? 'Zoom is switched off' : 'Zoom works', 'Allow zoom: people with weak eyes need it.', 1);
  add('tel', 'phone', 6, tel.length > 0, 'Tap to call', tel.length ? tel.length + ' tap-to-call link' + (tel.length > 1 ? 's' : '') : 'The phone number cannot be tapped', 'Make the number a tap-to-call link.', phoneSeen && b.phone ? 1 : 0);
  const imgs = N('img').filter((n) => !/^(presentation|none)$/.test(n.a.role || '')), noSize = imgs.filter((n) => !(n.a.width && n.a.height) && !/aspect-ratio|height/.test(n.a.style || ''));
  add('size', 'phone', 2, imgs.length ? (noSize.length === 0 ? 1 : noSize.length <= imgs.length / 2 ? .5 : 0) : null, 'Pictures do not make the page jump', imgs.length ? `${imgs.length - noSize.length} of ${imgs.length} pictures have a size` : '', 'Give every picture a width and height.');
  const block = N('script').filter((n) => n.a.src && !('async' in n.a) && !('defer' in n.a) && n.a.type !== 'module' && n.start < (low.indexOf('<body') < 0 ? 1e9 : low.indexOf('<body')));
  add('block', 'phone', 3, block.length === 0 ? 1 : block.length <= 2 ? .5 : 0, 'Nothing holds up the first view', block.length ? block.length + ' scripts load before anything shows' : 'No blocking scripts', 'Load scripts after the words (defer).');
  add('weight', 'phone', 3, p.bytes < 150e3 ? 1 : p.bytes < 500e3 ? .5 : 0, 'Light page file', Math.round(p.bytes / 1000) + ' KB of page code, before pictures', 'Trim it under 150 KB.');
  /* trust */
  add('services', 'trust', 6, svc.length ? (named.length >= Math.min(4, svc.length) ? 1 : named.length ? .5 : 0) : null, 'Services named', named.length ? named.slice(0, 5).map((v) => v.name).join(', ') : 'No service is named', 'Name each service in the words customers use.');
  const inner = new Set(N('a').map((n) => n.a.href || '').filter((h) => h && !/^(#|tel:|mailto:|sms:|javascript:|https?:|\/\/)/i.test(h) || (b.domain && h.includes(b.domain))).map((h) => h.replace(/[#?].*$/, '').replace(/^https?:\/\/[^/]+/, '')).filter((h) => h && h !== '/' && !/^(index\.html)?$/.test(h)));
  add('pages', 'trust', 4, inner.size >= 4 ? 1 : inner.size ? .5 : 0, 'Links to pages about each service', inner.size ? inner.size + ' other pages linked' : 'One page only: nothing else to rank', 'One page per main service, linked from here.');
  const q = [...N('h2'), ...N('h3'), ...N('h4'), ...N('summary'), ...N('dt'), ...N('button')].filter((n) => /\?\s*$/.test(squash(n.text || '')) || (n.tag === 'summary')).length || (/faq|frequently asked/i.test(body) ? 1 : 0);
  add('faq', 'trust', 4, q >= 3 ? 1 : q ? .5 : 0, 'Real questions answered', q ? q + ' question' + (q > 1 ? 's' : '') + ' found' : 'No questions answered', 'Answer 4 to 6 questions customers ask on the phone. AI answers quote pages like that.');
  const noalt = N('img').filter((n) => !('alt' in n.a)); add('alt', 'trust', 3, N('img').length ? (noalt.length === 0 ? 1 : noalt.length <= N('img').length / 2 ? .5 : 0) : null, 'Pictures described', N('img').length ? `${N('img').length - noalt.length} of ${N('img').length} have a description` : '', 'Describe each picture in a few words: what job, which town.');
  const rev = /writereview|g\.page|maps\.app\.goo\.gl|google\.[a-z.]+\/maps\/place|\breviews?\b|testimonial/i.test(p.src); add('reviews', 'trust', 3, rev, 'A way to the reviews', rev ? 'Found' : 'No link to reviews', 'Link to the Google reviews. Never type reviews in yourself.');
  const cta = [...N('a'), ...N('button')].some((n) => /\b(call|book|quote|estimate|schedule|appointment|order|reserve|contact|get started|directions)\b/i.test(squash(n.text))); add('cta', 'trust', 4, cta, 'One clear next step', cta ? 'Found a button to call, book or ask' : 'No clear button', 'One button at the top: call, book or get a quote.');
  const years = [...body.matchAll(/(?:©|copyright)\s*(?:\d{4}\s*[-–]\s*)?((?:19|20)\d{2})/gi)].map((m) => +m[1]), yr = years.length ? Math.max(...years) : 0, now = new Date().getFullYear();
  add('fresh', 'trust', 2, yr ? yr >= now - 1 : null, 'Looks looked after', yr ? 'Footer says ' + yr : '', 'Update the year and check hours, prices and staff.');
  const gen = [...N('a')].filter((n) => /^(click here|here|read more|learn more|more)$/i.test(squash(n.text))).length; add('links', 'trust', 2, gen <= 1 ? 1 : gen <= 3 ? .5 : 0, 'Links say where they go', gen ? gen + ' links just say "click here" or "read more"' : 'Clear link words', 'Use the service name as the link text.');
  /* share */
  const og = ['og:title', 'og:description', 'og:image'].filter((k) => p.meta(k)); add('og', 'share', 4, og.length === 3 ? 1 : og.length ? .5 : 0, 'Picture and title when the link is texted', og.length === 3 ? 'All three set' : og.length ? 'Missing: ' + ['og:title', 'og:description', 'og:image'].filter((k) => !og.includes(k)).map((k) => k.slice(3)).join(', ') : 'A shared link shows no picture', 'Add the share title, text and one real photo.');
  add('icon', 'share', 2, N('link').some((n) => /icon/i.test(n.a.rel || '')), 'Site icon', N('link').some((n) => /icon/i.test(n.a.rel || '')) ? 'Found' : 'No icon', 'Add the logo as the icon; Google shows it next to the result.');
  const lang = N('html')[0]?.a.lang; add('lang', 'share', 2, !!lang, 'Language set', lang ? (/^en/i.test(lang) ? 'English' : 'Set to ' + lang) : 'Not set', 'Say the page is in English.', 1);
  const http = [...p.nodes].filter((n) => /^http:\/\//i.test(n.a.src || '') || (n.tag === 'link' && /stylesheet/i.test(n.a.rel || '') && /^http:\/\//i.test(n.a.href || ''))).length; add('mixed', 'share', 3, http === 0, 'Everything loads safely', http ? http + ' files load without the padlock' : 'No unsafe files', 'Change http:// to https:// for those files.', 1);
  const brk = p.broken.length; add('ldok', 'share', 2, p.ld.length || brk ? !brk : null, 'Data block has no errors', brk ? 'Broken: ' + cut(p.broken[0], 80) : 'Reads fine', 'Replace the broken block.', 1);
  const live = C.filter((c) => c.ok !== null), sum = (l) => l.reduce((s, c) => s + c.w * c.ok, 0), tot = (l) => l.reduce((s, c) => s + c.w, 0);
  const pct = (l) => (tot(l) ? Math.round(100 * sum(l) / tot(l)) : null);
  const T0 = tot(live); live.forEach((c) => { c.gain = Math.round(100 * c.w * (1 - c.ok) / T0); }); let score = pct(live); if (live.find((c) => c.id === 'noindex').ok === 0) score = Math.min(score, 20);
  return { foreign: foreign(p), score, words, bytes: p.bytes, title: t, desc, checks: C, groups: GROUPS.map(([id, name]) => ({ id, name, score: pct(live.filter((c) => c.g === id)) })), pass: live.filter((c) => c.ok === 1).length, of: live.length, blocked: live.find((c) => c.id === 'noindex').ok === 0, empty: words < 5 && p.nodes.length < 5 };
}
export const worst = (a, n = 5) => a.checks.filter((c) => c.ok !== null && c.ok < 1).sort((x, y) => y.w * (1 - y.ok) - x.w * (1 - x.ok)).slice(0, n);

/* the whole site, when more saved pages are there: what one page alone cannot show. pages = [{name, html}], home first */
export function siteCheck(pages) {
  const rows = pages.map((x) => { const p = read(x.html); return { name: x.name, title: p.title, desc: p.meta('description'), words: p.text ? p.text.split(' ').length : 0, h1: p.all('h1').length, hidden: /noindex/i.test(p.meta('robots')) }; });
  const same = (k) => { const m = new Map(); for (const r of rows) { const v = r[k].toLowerCase(); if (v) m.set(v, [...(m.get(v) || []), r]); } return [...m.values()].filter((l) => l.length > 1); }, names = (l) => l.slice(0, 4).map((r) => r.name).join(', ') + (l.length > 4 ? ' and ' + (l.length - 4) + ' more' : ''), out = [];
  for (const l of same('title')) out.push({ w: 5, name: l.length + ' pages share one title', saw: `"${cut(l[0].title, 70)}" on ${names(l)}`, fix: 'Give each page its own title: the service, the town, the name.' });
  const no = rows.filter((r) => !r.title), hid = rows.filter((r) => r.hidden), thin = rows.filter((r) => r.words < 120 && !r.hidden), nd = rows.filter((r) => !r.desc), nh = rows.filter((r) => !r.h1);
  if (hid.length) out.push({ w: 6, name: hid.length + (hid.length > 1 ? ' pages are' : ' page is') + ' hidden from Google', saw: names(hid), fix: 'Remove "noindex" from pages people should find. A thank-you page may stay hidden.' });
  if (no.length) out.push({ w: 5, name: no.length + (no.length > 1 ? ' pages have' : ' page has') + ' no title', saw: names(no), fix: 'Write one for each.' });
  for (const l of same('desc')) out.push({ w: 3, name: l.length + ' pages share one description', saw: names(l), fix: 'Describe what is on that page only.' });
  if (nd.length) out.push({ w: 3, name: nd.length + (nd.length > 1 ? ' pages have' : ' page has') + ' no description', saw: names(nd), fix: 'One or two sentences each.' });
  if (nh.length) out.push({ w: 3, name: nh.length + (nh.length > 1 ? ' pages have' : ' page has') + ' no main headline', saw: names(nh), fix: 'One headline that says what the page is about.' });
  if (thin.length) out.push({ w: 2, name: thin.length + (thin.length > 1 ? ' pages have' : ' page has') + ' little to read', saw: names(thin) + ': under 120 words', fix: 'Add real answers, or fold the page into a stronger one.' });
  return { rows, issues: out.sort((a, b) => b.w - a.w) };
}

/* ------------------------------------------------------------------ the corrected copy: only what can be fixed without inventing anything */
export function fixPage(html, x) {
  const b = biz(x), before = audit(html, x), bad = (id) => { const c = before.checks.find((k) => k.id === id); return c && c.ok !== null && c.ok < 1; }, done = []; let s = String(html || '');
  if (!/<html[\s>]/i.test(s)) s = '<!doctype html>\n<html lang="en">\n' + (/<head[\s>]/i.test(s) ? '' : '<head>\n</head>\n') + s + '\n</html>';
  if (!/<head[\s>]/i.test(s)) s = s.replace(/<html[^>]*>/i, (m) => m + '\n<head>\n</head>');
  const drop = (test) => { const p = read(s); for (const n of p.nodes.filter(test).reverse()) s = s.slice(0, n.start) + s.slice(n.end); };
  const put = (line) => { s = s.replace(/<head[^>]*>/i, (m) => m + '\n' + line); }, metaIs = (k) => (n) => n.tag === 'meta' && (n.a.name || n.a.property || '').toLowerCase() === k;
  if (!/<meta[^>]+charset/i.test(s)) put('<meta charset="utf-8">');
  if (bad('noindex')) { drop((n) => metaIs('robots')(n) || metaIs('googlebot')(n)); done.push(['noindex', 'Took out the line that hid the page from Google']); }
  if (bad('title') || bad('titletrade') || bad('towntitle')) { drop((n) => n.tag === 'title' && !insideSvg(s, n.start)); put(`<title>${esc(homeTitle(b))}</title>`); done.push(['title', `New title: ${homeTitle(b)}`]); }
  if (bad('desc')) { drop(metaIs('description')); put(`<meta name="description" content="${esc(homeDesc(b))}">`); done.push(['desc', 'New description with the services, the town and the phone']); }
  if (bad('viewport') || bad('zoom')) { drop(metaIs('viewport')); put('<meta name="viewport" content="width=device-width, initial-scale=1">'); done.push(['viewport', 'Fits a phone screen and can be zoomed']); }
  if (bad('canonical') && b.domain) { put(`<link rel="canonical" href="${esc(site(b))}">`); done.push(['canonical', 'One official address: ' + site(b)]); }
  if (bad('lang') && !foreign(read(html))) { s = s.replace(/<html([^>]*)>/i, (m, a) => `<html lang="en"${a.replace(/\slang=("[^"]*"|'[^']*'|\S*)/i, '')}>`); done.push(['lang', 'Language set to English']); }
  if (bad('schema') || bad('stars') || bad('ldok')) {
    const LOC = Object.values(TRADES).map((z) => z.schema).concat('LocalBusiness', 'Organization');
    drop((n) => { if (n.tag !== 'script' || !/ld\+json/i.test(n.a.type || '')) return false; try { const o = []; flat(JSON.parse(n.text.trim()), o); return o.some((k) => typesOf(k).some((z) => LOC.includes(z))); } catch (e) { return true; } });
    s = s.replace(/<\/head\s*>/i, (m) => schemaTag(b) + '\n' + m); done.push(['schema', 'Added the business facts Google can read']);
  }
  if (bad('mixed')) { s = s.replace(/(<(?:img|script|iframe|source|video|audio|embed)\b[^>]*\ssrc=["']?)http:\/\//gi, '$1https://').replace(/(<link\b[^>]*\shref=["']?)http:\/\//gi, '$1https://'); done.push(['mixed', 'Files now load with the padlock (check each one opens)']); }
  if (bad('tel') && digits(b.phone).length === 10) { const n = wrapPhone(s, b); if (n) { s = n; done.push(['tel', 'The phone number can be tapped to call']); } }
  return { html: s, done };
}
const insideSvg = (s, at) => { const h = s.slice(0, at).toLowerCase(); return h.lastIndexOf('<svg') > h.lastIndexOf('</svg'); };
function wrapPhone(s, b) {
  const d = digits(b.phone), re = new RegExp('(?:\\+?1[\\s.-]?)?\\(?' + d.slice(0, 3) + '\\)?[\\s.-]*' + d.slice(3, 6) + '[\\s.-]*' + d.slice(6), 'g'), from = s.toLowerCase().indexOf('<body'); let m, tries = 0; re.lastIndex = Math.max(0, from);
  while (tries++ < 40 && (m = re.exec(s))) {
    const pre = s.slice(0, m.index), low = pre.toLowerCase();
    if (pre.lastIndexOf('<') > pre.lastIndexOf('>') || ['a', 'script', 'style', 'textarea', 'button'].some((t) => { const o = [...low.matchAll(new RegExp('<' + t + '[\\s>]', 'g'))].at(-1); return o && o.index > low.lastIndexOf('</' + t); }) || low.lastIndexOf('<!--') > low.lastIndexOf('-->')) continue;
    return pre + `<a href="tel:+1${d}">${m[0]}</a>` + s.slice(m.index + m[0].length);
  }
  return null;
}
export function compare(a, z) { const of = Object.fromEntries(a.checks.map((c) => [c.id, c])); return { from: a.score, to: z.score, fixed: z.checks.filter((c) => c.ok === 1 && of[c.id] && of[c.id].ok !== null && of[c.id].ok < 1), worse: z.checks.filter((c) => c.ok !== null && of[c.id] && of[c.id].ok !== null && c.ok < of[c.id].ok), left: worst(z, 99) }; }

/* ------------------------------------------------------------------ schema.org */
export function schemaFor(x) {
  const b = x && x.T && x.blurbs ? x : biz(x), u = site(b), id = (u || '') + '#business', o = { '@type': b.T.schema, '@id': id, name: b.name };
  if (u) o.url = u; if (digits(b.phone).length === 10) o.telephone = '+1-' + digits(b.phone).replace(/(\d{3})(\d{3})(\d{4})/, '$1-$2-$3'); if (b.email) o.email = b.email;
  if (b.about || b.tagline) o.description = b.about || b.tagline;
  if (b.town) { o.address = { '@type': 'PostalAddress' }; if (b.address) o.address.streetAddress = b.address; o.address.addressLocality = b.town; if (b.state) o.address.addressRegion = b.state; if (b.zip) o.address.postalCode = b.zip; o.address.addressCountry = 'US'; }
  const h = hoursOf(b.hours).rows; if (h.length) o.openingHoursSpecification = h.map((r) => ({ '@type': 'OpeningHoursSpecification', dayOfWeek: r.days, opens: r.opens, closes: r.closes }));
  const area = [b.town, ...b.areas].filter(Boolean); if (area.length && (b.T.van || b.areas.length)) o.areaServed = area.map((a) => ({ '@type': 'City', name: a + (b.state ? ', ' + b.state : '') }));
  if (b.services.length) o.hasOfferCatalog = { '@type': 'OfferCatalog', name: 'Services', itemListElement: servicesOf(b).map((v) => ({ '@type': 'Offer', itemOffered: { '@type': 'Service', name: v.name } })) };
  if (b.profile) o.sameAs = [b.profile];
  const g = [o]; if (u) g.push({ '@type': 'WebSite', '@id': u + '#website', url: u, name: b.name, publisher: { '@id': id } });
  return { '@context': 'https://schema.org', '@graph': g };
}
export const schemaTag = (x) => '<script type="application/ld+json">\n' + JSON.stringify(schemaFor(x), null, 1).replace(/</g, '\\u003c') + '\n</script>';
export function schemaMissing(x) { const b = biz(x); return [[!b.phone, 'phone'], [!b.address && !b.T.van, 'street address'], [!hoursOf(b.hours).rows.length, 'opening hours'], [!b.domain, 'web address'], [!b.services.length, 'their own list of services']].filter((k) => k[0]).map((k) => k[1]); }

/* a careful draft for the owner of the business to OK, or '' when only they can answer */
export const answerFor = (q) => ANSWERS[q] || '';
export const askText = (list) => list.map((q) => q + '\n' + (answerFor(q) || '[Ask them: only they know this]')).join('\n\n');

/* ------------------------------------------------------------------ which searches, answered by which page. Rank is a rule, not a volume:
   5 = they need it now, 4 = the service and the town, 3 = comparing, 2 = asking. Real numbers come only from an import. */
export function searches(x, imported) {
  const b = biz(x), out = [], seen = new Set(), t = b.town.toLowerCase();
  const add = (q, page, rank, kind) => { q = q.toLowerCase().replace(/\s+/g, ' ').trim(); if (!q || seen.has(q)) return; seen.add(q); out.push({ q, page, rank, kind }); };
  for (const m of b.T.main) { add(`${m} ${t}`, 'home', 4, 'ready'); add(`${m} near me`, 'home', 4, 'ready'); } add(`best ${b.T.main[0]} ${t}`, 'home', 3, 'comparing'); add(b.name, 'home', 3, 'by name');
  for (const v of servicesOf(b)) { v.q.forEach((q, i) => { add(`${q} ${t}`, v.slug, v.urgent ? 5 : 4, 'ready'); if (i === 0) { add(`${q} near me`, v.slug, v.urgent ? 5 : 4, 'ready'); if (!/cost|menu/.test(q)) add(`${q} cost`, v.slug, 3, 'comparing'); } }); v.ask.forEach((a) => add(a.replace(/\?$/, ''), v.slug, 2, 'asking')); }
  for (const a of b.areas) { b.T.main.slice(0, 1).forEach((m) => add(`${m} ${a}`, 'area-' + slug(a), 3, 'ready')); const u = servicesOf(b)[0]; if (u) add(`${u.q[0]} ${a}`, 'area-' + slug(a), 3, 'ready'); }
  if (imported) { const by = new Map(imported.map((r) => [r.q, r])); for (const r of out) { const k = by.get(r.q); if (k) { Object.assign(r, { seen: k.seen, clicks: k.clicks, pos: k.pos }); by.delete(r.q); } }
    for (const k of by.values()) { let page = 'home', n = 0; for (const v of servicesOf(b)) for (const q of [v.name.toLowerCase(), ...v.q]) if (has(k.q, q) && q.length > n) { n = q.length; page = v.slug; } out.push({ q: k.q, page, rank: 3, kind: 'theirs', seen: k.seen, clicks: k.clicks, pos: k.pos }); } }
  return out.sort((p, q) => (q.seen || 0) - (p.seen || 0) || q.rank - p.rank);
}
/* Google Search Console > Performance > Export (Queries.csv): Top queries, Clicks, Impressions, CTR, Position */
export function readConsole(csv) {
  const sep = (csv.split('\n')[0].match(/\t/g) || []).length ? '\t' : ',', row = (l) => { const o = [], re = sep === ',' ? /("(?:[^"]|"")*"|[^,]*)(?:,|$)/g : /([^\t]*)(?:\t|$)/g; let m; while ((m = re.exec(l)) && (m[0] || o.length === 0)) o.push(m[1].replace(/^"|"$/g, '').replace(/""/g, '"').trim()); return o; };
  const L = String(csv).replace(/^\ufeff/, '').split(/\r?\n/).filter((l) => l.trim()); if (L.length < 2) return [];
  const H = row(L[0]).map((h) => h.toLowerCase()), at = (re) => H.findIndex((h) => re.test(h)), iq = at(/quer|keyword|search term/), ii = at(/impression/), ic = at(/click/), ip = at(/position/); if (iq < 0 || ii < 0) return [];
  const num = (v) => { const n = parseFloat(String(v || '').replace(/[,%\s]/g, '')); return isFinite(n) ? n : 0; };
  return L.slice(1).map(row).filter((r) => r[iq]).map((r) => ({ q: r[iq].toLowerCase(), seen: num(r[ii]), clicks: ic < 0 ? 0 : num(r[ic]), pos: ip < 0 ? 0 : num(r[ip]) }));
}

/* ------------------------------------------------------------------ the page plan */
export function pagePlan(x, max = 5) {
  const b = biz(x), sv = servicesOf(b), t = place(b), all = searches(b), forPage = (k) => all.filter((s) => s.page === k), T = b.T, P = [];
  const near = b.areas.length ? b.areas.slice(0, 4).join(', ') : '';
  P.push({ id: 'home', kind: 'home', name: 'Home', path: '/', title: homeTitle(b), desc: homeDesc(b), h1: `${main(b)} in ${t}`, parts: ['What we do', near ? `Where we work: ${b.town}, ${near}` : `Find us in ${b.town}`, 'How it works', 'What customers say (a link to their Google reviews)', 'Questions people ask', 'Hours, phone and map'], ask: sv.flatMap((v) => v.ask.slice(0, 1)).slice(0, 4), needs: ['One wide real photo', 'Phone at the top', 'Link to their Google reviews'] });
  for (const v of sv) P.push({ id: v.slug, kind: 'service', name: v.name, path: '/' + v.slug, urgent: v.urgent, theirs: v.theirs, title: fit([`${v.name} in ${t} | ${b.name}`, `${v.name} in ${b.town} | ${b.name}`, `${v.name} in ${b.town}`], 60), desc: fit([`${v.name} in ${b.town}${near ? ' and nearby' : ''}. What it includes, how it works and what changes the price.${b.phone ? ` Call ${b.phone}.` : ''}`, `${v.name} in ${b.town}. What it includes and how it works.`], 155), h1: `${v.name} in ${b.town}`, parts: [v.urgent ? 'Need it now? Call first' : 'Signs you need it', 'What we do, step by step', 'What changes the price', 'Two finished jobs with photos', 'Questions people ask'], ask: v.ask, needs: ['Two photos of real jobs', 'What changes the price, in the owner’s words', v.theirs ? '' : 'Ask first: do they offer this?'].filter(Boolean) });
  P.push({ id: 'contact', kind: 'contact', name: 'Contact', path: '/contact', title: fit([`Contact ${b.name}, ${t}`, `Contact ${b.name}`], 60), desc: fit([`Phone, hours and directions for ${b.name} in ${t}.${b.phone ? ` Call ${b.phone}.` : ''}`, `Phone, hours and directions, ${b.town}.`], 155), h1: `Contact ${b.name}`, parts: ['Phone and hours', 'Map and parking', 'A short form: name, phone, what you need'], ask: ['Which towns do you cover?'], needs: ['Hours checked with the owner'] });
  for (const a of b.areas) P.push({ id: 'area-' + slug(a), kind: 'town', name: a, path: '/areas/' + slug(a), title: fit([`${main(b)} in ${a}${b.state ? ', ' + b.state : ''} | ${b.name}`, `${main(b)} in ${a} | ${b.name}`, `${main(b)} in ${a}`], 60), desc: fit([`${main(b)} serving ${a}${b.state ? ', ' + b.state : ''} from ${b.town}. Jobs we have done there and how to reach us.${b.phone ? ` Call ${b.phone}.` : ''}`, `${main(b)} serving ${a} from ${b.town}.`], 155), h1: `${main(b)} in ${a}`, parts: [`Jobs we have done in ${a}`, 'What we do there most', `How fast we can get to ${a}`, 'Phone and hours'], ask: [], needs: [`At least one real job in ${a} with a photo`, 'Skip this page until you have that: Google treats copy-paste town pages as spam'] });
  const order = ['home', ...sv.filter((v) => v.urgent).map((v) => v.slug), ...sv.filter((v) => !v.urgent).map((v) => v.slug)], first = new Set([...order.slice(0, Math.max(1, max - 1)), 'contact']);
  P.forEach((p) => { p.searches = forPage(p.id); p.first = first.has(p.id); p.links = p.id === 'home' ? P.filter((q) => q.kind === 'service' || q.kind === 'contact').map((q) => q.path) : ['/', '/contact', ...P.filter((q) => q.kind === 'service' && q.id !== p.id).slice(0, 2).map((q) => q.path)].filter((l) => l !== p.path); });
  return P;
}
export function sitemap(x, only) { const b = biz(x), u = site(b) || 'https://their-domain.example/'; return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + pagePlan(x).filter((p) => !only || p.first).map((p) => `  <url><loc>${esc(u.replace(/\/$/, '') + p.path)}</loc></url>`).join('\n') + '\n</urlset>\n'; }
export const robots = (x) => `User-agent: *\nAllow: /\n\nSitemap: ${site(biz(x)) || 'https://their-domain.example/'}sitemap.xml\n`;
export function searchesCsv(x, imp) { const q = (s) => '"' + String(s ?? '').replace(/"/g, '""') + '"', pl = Object.fromEntries(pagePlan(x).map((p) => [p.id, p.path])); return 'search,page,kind,priority (5 = first),times seen,clicks,position\n' + searches(x, imp).map((s) => [q(s.q), q(pl[s.page] || '/'), q(s.kind), s.rank, s.seen ?? '', s.clicks ?? '', s.pos ?? ''].join(',')).join('\n') + '\n'; }

/* ------------------------------------------------------------------ the Google profile: words ready to paste */
export function profileText(x) {
  const b = biz(x), sv = servicesOf(b), names = sv.map((v) => v.name), l = names.length > 1 ? names.slice(0, -1).join(', ').toLowerCase() + ' and ' + names.at(-1).toLowerCase() : (names[0] || '').toLowerCase(), first = (b.areas.length ? [b.town, ...b.areas] : [b.town]).filter(Boolean);
  const d = [b.about || `${b.name} is a local ${b.T.label.toLowerCase()} in ${place(b)}.`, `We help with ${l}.`, b.areas.length ? `We work in ${first.join(', ')}.` : ''].filter(Boolean).join(' ');
  return { name: b.name, cat: b.T.gbp, cats: b.T.more.join('\n'), nap: [b.name, [b.address, b.town, [b.state, b.zip].filter(Boolean).join(' ')].filter(Boolean).join(', '), b.phone].filter(Boolean).join('\n'), area: first.map((a) => a + (b.state ? ', ' + b.state : '')).join('\n'), hours: hoursText(b.hours).join('\n'), link: (site(b) || 'https://their-domain.example/') + '?utm_source=google&utm_medium=organic&utm_campaign=profile', desc: cut(d, 750), services: sv.map((v) => (b.blurbs[v.name] ? `${v.name}: ${b.blurbs[v.name].replace(/[.]*$/, '.')}` : v.name)).join('\n'), ask: `Hi, this is ${b.name}. Thank you for coming to us. If you have a minute, an honest review helps other people in ${b.town} find us: [their review link]`, post: `${sv[0] ? sv[0].name + ' in ' + b.town + '.' : b.name + ', ' + b.town + '.'} ${trueLine(b)}${b.phone ? ' Call ' + b.phone + '.' : ''}`.trim() };
}
export const profileDone = (ticks) => { const all = PROFILE.flatMap((g) => g.items); const n = all.filter((i) => ticks && ticks[i[0]]).length; return { n, of: all.length, pct: Math.round(100 * n / all.length), next: all.find((i) => !(ticks && ticks[i[0]])) || null, left: all.filter((i) => !(ticks && ticks[i[0]])).reduce((s, i) => s + i[4], 0) }; };
/* three months of work for this client, from what is really left: open checks, open profile steps, pages not live yet. min = our estimate of the time it takes */
export function roadmap(x, a, st = {}) {
  const P = pagePlan(x), built = st.built || {}, ticks = st.ticks || {}, open = P.filter((p) => !built[p.id]), first = open.filter((p) => p.first && p.kind === 'service'), later = open.filter((p) => !p.first && p.kind === 'service'), towns = open.filter((p) => p.kind === 'town');
  const bad = a ? a.checks.filter((c) => c.ok !== null && c.ok < 1) : [], left = PROFILE.map((g) => g.items.filter((i) => !ticks[i[0]])), mins = (l) => l.reduce((s, i) => s + i[4], 0), page = (p) => ({ t: `${p.name} page`, min: 90 });
  const m = [[], [], []], add = (k, t, min) => m[k].push({ t, min });
  if (bad.length) add(0, `Home page: put ${bad.length} open point${bad.length > 1 ? 's' : ''} right`, 30 + bad.length * 10);
  const own = [...left[0], ...left[1]]; if (own.length) add(0, `Google profile: ${own.length === PROFILE[0].items.length + PROFILE[1].items.length ? 'claim it and set the facts' : own.length + ' steps on ownership and facts'}`, mins(own));
  first.slice(0, 1).forEach((p) => m[0].push(page(p))); add(0, 'Write down the starting numbers', 5);
  first.slice(1).forEach((p) => m[1].push(page(p))); const mid = [...left[2], ...left[3], ...left[4]]; if (mid.length) add(1, 'Google profile: services, real photos, asking for reviews', mins(mid));
  later.slice(0, 2).forEach((p) => m[2].push(page(p))); if (towns.length) add(2, `${towns[0].name} page, once there is a real job there to show`, 60); add(2, 'One post and three new photos', 15); add(2, 'Reply to every new review', 15); add(2, 'Second report: the same checks and their real numbers', 30);
  if (!m[1].length) add(1, 'One post, three new photos, reply to reviews', 30);
  return m.map((items, i) => ({ name: 'Month ' + (i + 1), items, min: items.reduce((s, k) => s + k.min, 0) }));
}
/* a note to a client who asked for the check. The owner reads it and sends it himself. */
export function note(x, a, agency) {
  const b = biz(x), w = worst(a, 3); if (!w.length) return `Hi, I checked the ${b.name} home page. It is in good shape: ${a.pass} of ${a.of} checks passed.`;
  return `Hi, I checked the ${b.name} home page the way you asked. ${a.pass} of ${a.of} checks passed. The ${w.length > 1 ? w.length + ' things' : 'thing'} I would fix first:\n\n${w.map((c, i) => `${i + 1}. ${c.name}. ${c.saw}${/[.!?"]$/.test(c.saw) ? '' : '.'}`).join('\n')}\n\nThe full report is attached. Want me to walk you through it? It takes ten minutes.${agency ? '\n\n' + agency : ''}`;
}
export { TRADES, PROFILE };
