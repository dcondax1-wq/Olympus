/* EMAIL + TEXT CAMPAIGNS: the pure part (no page, no network; the test and the command line use the same code).
   copy -> flows, a message -> email HTML that mail apps can read, texts -> length and cost in parts, the checks, and the files. */
import { COPY, ASK } from './copy.js?v=1';
import { LOOKS, TRADES } from './art.js?v=1';

export { LOOKS, TRADES };
export const SEASONS = ['winter', 'spring', 'summer', 'fall'];
export const FLOWS = [
  { id: 'welcome', name: 'Welcome', who: 'People who just joined the list', stop: 'Stops when they book, reply or opt out' },
  { id: 'quote', name: 'Quote follow-up', who: 'People who asked for a price and have not decided', stop: 'Stops on any answer: yes, no or later' },
  { id: 'winback', name: 'Win back', who: 'Past customers who have not been in for a while', stop: 'Stops when they book, reply or opt out' },
  { id: 'seasonal', name: 'Seasonal', who: 'The whole list, once a season', stop: 'One email and at most one text a season' },
  { id: 'reminder', name: 'Reminder', who: 'Customers whose next visit is due', stop: 'Stops when they book' },
  { id: 'thanks', name: 'Thank you', who: 'Everyone, after a visit. Same words for all', stop: 'Ends by itself. Never offer anything for a review' },
];
export const flowName = (id) => (FLOWS.find((f) => f.id === id) || { name: id[0].toUpperCase() + id.slice(1) }).name;
export const SAMPLE = { name: '', phone: '(555) 555-0100', city: 'Your City', address: '100 Sample Street, Your City, ST 00000', email: 'hello@example.com', link: 'https://example.com/book', review: 'https://example.com/review', signer: '', line: '' };
const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
export { esc };

/* ---------- words ---------- */
const cache = {};
export function flowsOf(trade) {
  if (cache[trade]) return cache[trade];
  const out = {}; let cur = null, msg = null, para = [];
  const flush = () => { if (para.length && msg) { if (msg.kind === 'text') msg.body = (msg.body ? msg.body + ' ' : '') + para.join(' '); else msg.blocks.push({ type: 'text', t: para.join(' ') }); } para = []; };
  for (const raw of (COPY[trade] || '').split('\n')) {
    const l = raw.trim(); let m;
    if ((m = /^# (\w+)$/.exec(l))) { flush(); msg = null; cur = out[m[1]] = []; continue; }
    if ((m = /^@(\d+) (email|text)(?: \| (.*))?$/.exec(l))) {
      flush(); const [subject = '', pre = '', head = ''] = (m[3] || '').split(' | ');
      msg = m[2] === 'text' ? { kind: 'text', day: +m[1], hour: 11, body: '' } : { kind: 'email', day: +m[1], hour: 9, subject, pre, blocks: [{ type: 'hero', t: head }] };
      cur.push(msg); continue;
    }
    if (!l) { flush(); continue; }
    if (!msg) continue;
    if (msg.kind === 'email' && /^- /.test(l)) {
      flush(); const s = l.slice(2), i = s.search(/: /), row = i > 0 && i < 34 ? { k: s.slice(0, i), v: s.slice(i + 2) } : { k: '', v: s }, last = msg.blocks[msg.blocks.length - 1];
      if (last.type === 'list') last.rows.push(row); else msg.blocks.push({ type: 'list', rows: [row] });
      continue;
    }
    if (msg.kind === 'email' && (m = /^>(rev)? (.*?)(?: @(tel))?$/.exec(l))) { flush(); msg.blocks.push({ type: 'btn', t: m[2], to: m[1] || m[3] || 'link' }); continue; }
    para.push(l);
  }
  flush();
  for (const id of Object.keys(out)) out[id].forEach((x) => { if (x.kind === 'email') x.blocks.push({ type: 'sign' }); });
  return (cache[trade] = out);
}
export const clone = (o) => JSON.parse(JSON.stringify(o));
export const askFor = (trade, flow) => ((ASK[trade] || {})[flow] || []);

/* ---------- names and places ---------- */
export const sampleName = (trade) => 'Sample ' + LOOKS[trade].name;
export function fill(shop) {
  const o = { ...SAMPLE, ...Object.fromEntries(Object.entries(shop || {}).filter(([, v]) => v !== '' && v != null)) };
  if (!o.name) o.name = sampleName(o.trade || 'barber');
  if (!o.signer) o.signer = '';
  return o;
}
/* the merge words of the mail services a small shop is likely to have. Plain = words in brackets, for sending by hand */
export const PLATFORMS = {
  mailchimp: { name: 'Mailchimp', first: '*|IF:FNAME|**|FNAME|**|ELSE:|*there*|END:IF|*', unsub: '*|UNSUB|*' },
  klaviyo: { name: 'Klaviyo', first: "{{ first_name|default:'there' }}", unsub: '{% unsubscribe_link %}' },
  brevo: { name: 'Brevo', first: '{{ contact.FIRSTNAME | default : "there" }}', unsub: '{{ unsubscribe }}' },
  plain: { name: 'By hand', first: '[first name]', unsub: '' },
};
function sub(s, shop, first) {
  const f = fill(shop);
  return String(s || '').replace(/\{(name|shop|city|phone|signer|link|review)\}/g, (_, k) => (k === 'name' ? first : k === 'shop' ? f.name : f[k]));
}
export const PREVIEW_FIRST = 'Sam';

/* ---------- colour ---------- */
const rgb = (h) => { const m = /^#?([0-9a-f]{6})$/i.exec(h || ''); return m ? [0, 2, 4].map((i) => parseInt(m[1].slice(i, i + 2), 16)) : [0, 0, 0]; };
const lum = (h) => { const [r, g, b] = rgb(h).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
export const contrast = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
export const inkOn = (h) => (contrast(h, '#FFFFFF') >= 4.5 ? '#FFFFFF' : contrast(h, '#14161C') >= 4.5 ? '#14161C' : '#000000');
/* the shop's colour as text on white: darkened until it can be read */
export function readable(h, on = '#FFFFFF') { let c = rgb(h), hex = h; for (let i = 0; i < 24 && contrast(hex, on) < 4.5; i++) { c = c.map((v) => Math.round(v * 0.9)); hex = '#' + c.map((v) => v.toString(16).padStart(2, '0')).join(''); } return hex; }

/* an offer never sits next to a review request: paying for reviews is not allowed */
const offerOn = (shop, msg) => !!(shop.offer && shop.offer.on && shop.offer.t && !msg.nooffer && !(msg.blocks || []).some((b) => b.to === 'rev'));

/* ---------- the email ---------- */
const FONT = "'Avenir Next',Avenir,'Segoe UI',Helvetica,Arial,sans-serif";
export const dialable = (p) => String(p || '').replace(/[^\d+]/g, '');
/* only web, mail and phone links may enter an email: a typed "javascript:" never becomes a button */
export function safeUrl(u) { u = String(u || '').trim(); if (/^(https?:|mailto:|tel:)/i.test(u)) return u; if (!u || /^[a-z][a-z0-9+.-]*:/i.test(u)) return ''; return 'https://' + u; }

export function renderEmail(msg, shop, o = {}) {
  const trade = shop.trade, K = LOOKS[trade], S = fill(shop), pf = PLATFORMS[o.platform || 'plain'], first = o.first || pf.first;
  const acc = shop.color || K.accent, accInk = inkOn(acc), accT = readable(acc), ed = !!o.edit, D = !!o.dark;
  const c = { page: D ? '#111214' : K.soft, paper: D ? '#1C1D21' : '#FFFFFF', ink: D ? '#F1F1F3' : '#1B1D22', mute: D ? '#B4B7BF' : '#565B66', line: D ? '#34363D' : '#E3E5EA', soft: D ? '#26282E' : K.soft, key: D ? '#F1F1F3' : accT };
  const T = (s) => sub(esc(s), { ...shop, name: esc(S.name), city: esc(S.city), phone: esc(S.phone), signer: esc(S.signer), link: esc(S.link), review: esc(S.review) }, first);
  const short = msg.blocks.every((b) => b.type !== 'list' && !(b.type === 'text' && String(b.t || '').length > 120)) && String(shop.line || '').length < 100;   // centred only when there is little to read
  const al = K.align === 'center' && short ? 'center' : 'left', tag = (i) => (ed ? ` data-i="${i}"` : ''), px = 'padding-left:36px;padding-right:36px;', font = `font-family:${FONT};`;
  const row = (i, inner, style = '', cls = '') => `<tr${tag(i)}><td class="px ${cls}" align="${al}" style="${px}${style}">${inner}</td></tr>`;
  const head = (i, t, dark) => `<h1 class="h1${dark ? '' : ' ink'}" style="margin:0;text-wrap:balance;${font}font-size:${K.caps ? 46 : 42}px;line-height:${K.caps ? 1.02 : 1.08};font-weight:${K.caps ? 800 : 700};letter-spacing:${K.caps ? '-0.5px' : '-1px'};${K.caps ? 'text-transform:uppercase;' : ''}color:${dark ? K.on : c.ink};">${T(t)}</h1>`;
  const img = (src, alt, r = 0) => `<img src="${src}" width="600" alt="${esc(alt)}" style="display:block;width:100%;max-width:600px;height:auto;border:0;${r ? `border-radius:${r}px;` : ''}">`;
  const heroAlt = `${K.name} illustration`, heroSrc = o.hero || 'images/hero.jpg';
  const url = (b) => (b.to === 'tel' ? 'tel:' + dialable(S.phone) : safeUrl(b.to === 'rev' ? S.review : b.url || S.link) || 'https://example.com');
  const btn = (b) => {
    const pad = '16px 30px', full = K.btn === 'full', line = K.btn === 'line', r = { pill: 999, round: 10, square: K.radius, full: 0, line: 2 }[K.btn];
    const bg = line ? 'transparent' : acc, ink = line ? c.key : accInk, bd = line ? c.key : acc;
    return `<table role="presentation" cellpadding="0" cellspacing="0" border="0"${full ? ' width="100%"' : ''}${al === 'center' ? ' align="center"' : ''}><tr><td align="center" bgcolor="${line ? '' : acc}" style="border-radius:${r}px;background:${bg};"><a href="${ed ? '#' : esc(url(b))}" style="display:block;padding:${pad};${font}font-size:17px;line-height:1.2;font-weight:700;color:${ink};text-decoration:none;border:2px solid ${bd};border-radius:${r}px;">${T(b.t)}</a></td></tr></table>`;
  };
  const list = (b) => {
    const cell = (inner, st = '') => `<td valign="top" align="left" style="${font}font-size:17px;line-height:1.5;color:${c.ink};${st}" class="ink">${inner}</td>`;
    const kv = (r) => (r.k ? `<strong style="font-weight:700;">${T(r.k)}</strong><br>` : '') + `<span class="${r.k ? 'mute' : 'ink'}" style="color:${r.k ? c.mute : c.ink};">${T(r.v)}</span>`;
    const lineCss = (n) => (n ? `border-top:1px solid ${c.line};` : '');
    const rows = b.rows.map((r, n) => {
      if (K.list === 'num') return `<tr><td valign="top" align="left" width="52" class="key" style="padding:14px 0;${lineCss(n)}${font}font-size:30px;line-height:1.1;font-weight:800;letter-spacing:-1px;color:${c.key};">${n + 1}</td>${cell(kv(r), 'padding:14px 0;' + lineCss(n))}</tr>`;
      if (K.list === 'check') return `<tr><td valign="top" align="left" width="36" style="padding:15px 0 11px;${lineCss(n)}"><div style="width:16px;height:16px;border-radius:${K.radius > 4 ? 8 : 0}px;background:${D ? '#F1F1F3' : acc};margin-top:4px;font-size:0;line-height:0;">&nbsp;</div></td>${cell(kv(r), 'padding:11px 0;' + lineCss(n))}</tr>`;
      if (K.list === 'cards') return `<tr>${cell(kv(r), `padding:14px 18px;background:${c.soft};border-radius:${Math.min(16, K.radius)}px;`).replace('class="ink"', 'class="ink soft"')}</tr><tr><td height="8" style="font-size:0;line-height:0;">&nbsp;</td></tr>`;
      return `<tr>${cell(kv(r), 'padding:13px 0;' + lineCss(n))}</tr>`;
    }).join('');
    return `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">${rows}</table>`;
  };
  let body = '';
  const blocks = msg.blocks.slice();
  if (S.line && shop.line) { const at = blocks.findIndex((b) => b.type === 'sign'); blocks.splice(at < 0 ? blocks.length : at, 0, { type: 'line', t: shop.line, auto: 1 }); }
  if (offerOn(shop, msg)) { const at = blocks.findIndex((b) => b.type === 'btn'); blocks.splice(at < 0 ? blocks.length : at, 0, { type: 'offer', ...shop.offer, auto: 1 }); }
  blocks.forEach((b) => {
    const i = b.auto ? 'shop' : msg.blocks.indexOf(b);
    if (b.type === 'hero') {
      const top = K.layout === 'top' || b.noart, h = top ? `<tr${tag(i)}><td class="px" align="${al}" bgcolor="${K.band}" style="${px}background:${K.band};padding-top:32px;padding-bottom:${b.noart ? 40 : 24}px;">${head(i, b.t, true)}</td></tr>` : row(i, head(i, b.t, false), 'padding-top:36px;padding-bottom:0;');
      const p = b.noart ? '' : `<tr${tag(i)}><td bgcolor="${K.band}" style="background:${K.band};font-size:0;line-height:0;">${img(heroSrc, heroAlt)}</td></tr>`;
      body += top ? h + p : p + h; body += `<tr><td height="${top ? 24 : 12}" style="font-size:0;line-height:0;">&nbsp;</td></tr>`;
    } else if (b.type === 'head') body += row(i, `<h2 class="ink" style="margin:0;${font}font-size:24px;line-height:1.2;font-weight:700;letter-spacing:-0.4px;color:${c.ink};">${T(b.t)}</h2>`, 'padding-top:14px;padding-bottom:6px;');
    else if (b.type === 'text') body += row(i, `<p class="ink" style="margin:0;${font}font-size:17px;line-height:1.6;color:${c.ink};">${T(b.t).replace(/\n/g, '<br>')}</p>`, 'padding-top:8px;padding-bottom:8px;');
    else if (b.type === 'list') body += row(i, list(b), 'padding-top:10px;padding-bottom:6px;');
    else if (b.type === 'btn') body += row(i, btn(b), 'padding-top:20px;padding-bottom:20px;');
    else if (b.type === 'photo') body += row(i, b.src ? img(o.photo ? o.photo(b) : b.src, b.alt || '', Math.min(16, K.radius)) : `<div style="padding:44px 16px;border:2px dashed ${c.mute};border-radius:12px;${font}font-size:16px;color:${c.mute};text-align:center;">Add a photo</div>`, 'padding-top:14px;padding-bottom:14px;');
    else if (b.type === 'rule') body += row(i, `<div style="border-top:1px solid ${c.line};font-size:0;line-height:0;">&nbsp;</div>`, 'padding-top:14px;padding-bottom:14px;');
    else if (b.type === 'line') body += row(i, `<p class="mute" style="margin:0;${font}font-size:16px;line-height:1.55;color:${c.mute};">${T(b.t)}</p>`, 'padding-top:6px;padding-bottom:10px;');
    else if (b.type === 'offer') body += row(i, `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td align="left" bgcolor="${K.band}" style="background:${K.band};border-radius:${Math.min(16, K.radius)}px;padding:20px 22px;${font}color:${K.on};"><div style="font-size:22px;line-height:1.25;font-weight:700;">${T(b.t)}</div>${b.ends ? `<div style="font-size:15px;line-height:1.5;padding-top:4px;">Until ${esc(niceDate(b.ends))}.${b.terms ? ' ' + T(b.terms) : ''}</div>` : ''}</td></tr></table>`, 'padding-top:16px;padding-bottom:4px;');
    else if (b.type === 'sign') body += row(i, `<p class="ink" style="margin:0;${font}font-size:17px;line-height:1.5;color:${c.ink};">${S.signer ? `${esc(S.signer)}<br>` : ''}<strong>${esc(S.name)}</strong></p>`, 'padding-top:10px;padding-bottom:36px;');
  });
  const unsub = pf.unsub ? `<a href="${pf.unsub}" class="mute" style="color:${c.mute};text-decoration:underline;">Unsubscribe</a>` : `<a href="${ed ? '#' : 'mailto:' + esc(S.email) + '?subject=Unsubscribe'}" class="mute" style="color:${c.mute};text-decoration:underline;">Unsubscribe</a>`;
  const legal = [trade === 'law' ? 'Attorney advertising. This email is general information, not legal advice.' : 'This is an advertisement.', `You get it because you gave ${esc(S.name)} your email address.`].join(' ');
  const foot = `<tr${ed ? ' data-i="foot"' : ''}><td class="px" align="${al}" style="${px}padding-top:26px;padding-bottom:40px;${font}font-size:14px;line-height:1.6;color:${c.mute};"><span class="mute">${esc(S.name)}, ${esc(S.address)}<br><a href="${ed ? '#' : 'tel:' + dialable(S.phone)}" class="mute" style="color:${c.mute};text-decoration:none;">${esc(S.phone)}</a><br>${legal}<br>${unsub} at any time.</span></td></tr>`;
  const mark = shop.logo ? `<img src="${o.logo || shop.logo}" height="40" alt="${esc(S.name)}" style="display:inline-block;height:40px;width:auto;border:0;">` : `<span style="${font}font-size:18px;line-height:1.3;font-weight:700;letter-spacing:-0.2px;color:${K.on};">${esc(S.name)}</span>`;
  const top = `<tr${ed ? ' data-i="shop"' : ''}><td class="px" align="${al}" bgcolor="${K.band}" style="${px}background:${K.band};padding-top:24px;padding-bottom:${K.layout === 'top' ? 0 : 20}px;">${mark}</td></tr>`;
  const rad = K.radius > 8 ? Math.min(20, K.radius) : 0;
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="supported-color-schemes" content="light dark">
<meta name="format-detection" content="telephone=no, date=no, address=no">
<title>${T(msg.subject)}</title>
<style>
body{margin:0;padding:0;-webkit-text-size-adjust:100%}
@media (max-width:620px){.px{padding-left:22px!important;padding-right:22px!important}.h1{font-size:${K.caps ? 38 : 34}px!important}.wrap{padding:0!important}.card{border-radius:0!important}}
${ed ? '' : `@media (prefers-color-scheme:dark){.page{background:#111214!important}.paper{background:#1C1D21!important}.ink{color:#F1F1F3!important}.mute{color:#B4B7BF!important}.key{color:#F1F1F3!important}.soft{background:#26282E!important}}`}
${ed ? `[data-i]{cursor:pointer}tr[data-i]:hover>td{box-shadow:inset 0 0 0 2px ${o.mark || '#6259D9'}}tr[data-i].on>td{box-shadow:inset 0 0 0 3px ${o.mark || '#6259D9'}}tr[data-i]:focus-visible{outline:3px solid ${o.mark || '#6259D9'};outline-offset:-3px}a{pointer-events:none}` : ''}
</style>
</head>
<body class="page" style="margin:0;padding:0;background:${c.page};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;font-size:1px;line-height:1px;">${T(msg.pre)}${ed ? '' : '&#847;&zwnj;&nbsp;'.repeat(40)}</div>
<table role="presentation" class="page" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:${c.page};"><tr><td align="center" class="wrap" style="padding:28px 12px;">
<table role="presentation" class="paper card" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;background:${c.paper};border-radius:${rad}px;overflow:hidden;">
${top}
${body}
</table>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;">${foot}</table>
</td></tr></table>
</body>
</html>`;
}

export function renderPlain(msg, shop, o = {}) {
  const S = fill(shop), pf = PLATFORMS[o.platform || 'plain'], first = o.first || pf.first, T = (s) => sub(s, shop, first), out = [];
  if (msg.kind === 'text') return textOut(msg, shop, o);
  const offer = offerOn(shop, msg) ? `${T(shop.offer.t)}${shop.offer.ends ? ` (until ${niceDate(shop.offer.ends)}${shop.offer.terms ? '. ' + T(shop.offer.terms) : ''})` : ''}` : '';
  let offered = !offer;
  for (const b of msg.blocks) {
    if (b.type === 'btn') { if (!offered) { out.push(offer); offered = true; } out.push(`${T(b.t)}: ${b.to === 'tel' ? S.phone : safeUrl(b.to === 'rev' ? S.review : b.url || S.link)}`); }
    else if (b.type === 'list') out.push(b.rows.map((r) => '- ' + (r.k ? T(r.k) + ': ' : '') + T(r.v)).join('\n'));
    else if (b.type === 'sign') { if (shop.line) out.push(T(shop.line)); if (!offered) { out.push(offer); offered = true; } out.push((S.signer ? S.signer + '\n' : '') + S.name); }
    else if (b.t) out.push(T(b.t));
  }
  out.push('--\n' + `${S.name}, ${S.address}\n${S.phone}\n` + (shop.trade === 'law' ? 'Attorney advertising. This email is general information, not legal advice.' : 'This is an advertisement.') + `\nYou get it because you gave ${S.name} your email address.\nUnsubscribe: ${pf.unsub || 'reply with the word UNSUBSCRIBE'}`);
  return out.join('\n\n') + '\n';
}

/* ---------- texts ---------- */
export const STOP = 'Reply STOP to opt out';
const GSM = "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà", GSMX = '^{}\\[~]|€';
export function textOut(msg, shop, o = {}) {
  const S = fill(shop), first = o.first || PLATFORMS[o.platform || 'plain'].first;
  return `${S.name}: ${sub(msg.body, shop, first).trim()} ${STOP}`;
}
export function parts(s) {
  let n = 0, odd = [];
  for (const ch of s) { if (GSM.includes(ch)) n++; else if (GSMX.includes(ch)) n += 2; else odd.push(ch); }
  if (odd.length) { const u = s.length; return { chars: u, parts: u <= 70 ? 1 : Math.ceil(u / 67), odd: [...new Set(odd)] }; }
  return { chars: n, parts: n <= 160 ? 1 : Math.ceil(n / 153), odd: [] };
}

/* ---------- the checks ---------- */
const CLAIMS = [
  [/\bguarantee[ds]?\b/i, 'Promises a guarantee. Keep it only if it is written down and true.'],
  [/(^|\s)#1\b|\bnumber one\b|\bthe best in\b|\bbest .{0,18} in (town|\{city\})/i, 'Says you are the best. Say something you can show.'],
  [/\b(5|five)[- ]star\b/i, 'Never ask for five stars, or claim them without proof.'],
  [/\b\d{1,3} ?% off\b|\bfree\b|\$\d/i, 'Names a price, a discount or "free". Put it in the Offer, with an end date.'],
  [/\b(risk[- ]free|act now|once in a lifetime|limited time|urgent|last chance)\b/i, 'Pressure words. They send mail to spam and people away.'],
  [/\b(cure[sd]?|painless|no side effects|permanent results)\b/i, 'A health promise you may not make.'],
  [/\bwe (will )?win\b|\bget you (the )?(money|compensation)\b/i, 'A promise about how a case ends. Lawyers may not make it.'],
];
export function wordsOf(msg) { return msg.kind === 'text' ? msg.body : [msg.subject, msg.pre, ...msg.blocks.flatMap((b) => [b.t || '', ...(b.rows || []).flatMap((r) => [r.k, r.v])])].join('\n'); }
/* level: stop = do not hand over yet, look = read it again */
export function check(shop, flow, msgs, o = {}) {
  const out = [], add = (level, t, go, i) => out.push({ level, t, go, i }), hasText = msgs.some((m) => m.kind === 'text'), hasMail = msgs.some((m) => m.kind === 'email');
  if (!shop.name) add('stop', 'Add the business name', 'shop');
  if (hasMail && !shop.address) add('stop', 'Add the postal address. US law wants it in every ad email', 'shop');
  if (hasMail && !shop.email) add('stop', 'Add the email address that sends and gets the replies', 'shop');
  const uses = msgs.map((m) => (m.kind === 'text' ? m.body : m.blocks.filter((b) => b.type === 'btn').map((b) => (b.to === 'tel' ? '{phone}' : b.to === 'rev' ? '{review}' : b.url ? '' : '{link}')).join(' ') + wordsOf(m))).join(' ');
  if (!shop.phone) add('stop', 'Add the phone number', 'shop');
  if (/\{link\}/.test(uses) && !safeUrl(shop.link)) add('stop', 'Add the page people book or ask on', 'shop');
  if (/\{review\}/.test(uses) && !safeUrl(shop.review)) add('stop', 'Add the review link', 'shop');
  if (/\{city\}/.test(uses) && !shop.city) add('stop', 'Add the town', 'shop');
  if (hasText && !shop.consent) add('stop', 'Texts: confirm that every number said yes in writing', 'shop');
  const of = shop.offer || {};
  if (of.on && of.t) { if (!of.ends) add('stop', 'The offer needs an end date', 'shop'); else if (of.ends < (o.today || new Date().toISOString().slice(0, 10))) add('stop', 'The offer has ended. Change the date or switch it off', 'shop'); }
  askFor(shop.trade, flow).forEach((q) => { if (!(shop.asks || {})[q]) add('stop', 'Ask the client: is this true? ' + q, 'ask', q); });
  let prev = -1;
  msgs.forEach((m, i) => {
    const w = wordsOf(m), n = `Message ${i + 1}: `;
    if (/\{(?!name|shop|city|phone|signer|link|review)\w*\}|\[\[|lorem|TODO/i.test(w)) add('stop', n + 'something is not filled in', 'msg', i);
    CLAIMS.forEach(([re, t]) => { if (re.test(w)) add('look', n + t, 'msg', i); });
    if (m.day < prev) add('stop', n + 'its day is before the message above it', 'msg', i); prev = m.day;
    if (m.kind === 'email') {
      const s = m.subject.replace(/\{shop\}/g, shop.name || sampleName(shop.trade)).replace(/\{name\}/g, 'Samantha');
      if (!s.trim()) add('stop', n + 'the subject is empty', 'msg', i);
      if (/^(re|fwd?):/i.test(s)) add('stop', n + 'the subject pretends to be a reply. That is not allowed', 'msg', i);
      if (s.length > 55) add('look', n + `the subject is ${s.length} letters. Phones cut it at about 40 to 55`, 'msg', i);
      if (/!!|\?\?|[A-Z]{5,}/.test(m.subject)) add('look', n + 'the subject shouts', 'msg', i);
      m.blocks.forEach((b) => { if (b.type === 'photo' && !b.src) add('stop', n + 'a photo is missing', 'msg', i); if (b.type === 'photo' && b.src && !b.alt) add('look', n + 'say what the photo shows, for people who cannot see it', 'msg', i); if (b.type === 'text' && !String(b.t || '').trim()) add('look', n + 'an empty paragraph', 'msg', i); });
      if (!m.blocks.some((b) => b.type === 'btn')) add('look', n + 'no button. People need one clear next step', 'msg', i);
    } else {
      const p = parts(textOut(m, shop, { first: 'Samantha' }));
      if (!m.body.trim()) add('stop', n + 'the text is empty', 'msg', i);
      if (p.parts > 1) add('look', n + `${p.chars} letters go out as ${p.parts} texts, and cost ${p.parts} times as much`, 'msg', i);
      if (p.odd.length) add('look', n + `"${p.odd.join(' ')}" makes the text cost more. Use a plain letter`, 'msg', i);
      if (m.hour < 8 || m.hour >= 20) add('stop', n + 'texts only between 8 in the morning and 8 in the evening', 'msg', i);
    }
  });
  if (shop.trade === 'law' && hasText) add('look', 'Many state bars limit texts to possible clients. Check first', 'msg', 0);
  return out;
}

/* ---------- time ---------- */
export const niceDate = (iso) => { const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(iso || ''); return m ? `${['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][m[2] - 1]} ${+m[3]}, ${m[1]}` : ''; };
export const clock = (h) => (h === 12 ? '12 noon' : h === 0 ? 'midnight' : (h % 12 || 12) + (h < 12 ? ' am' : ' pm'));
export const dayWord = (d, flow) => (d === 0 ? (flow === 'welcome' || flow === 'thanks' ? 'Right away' : 'First day') : d === 1 ? 'Next day' : 'Day ' + d);
export const when = (m, flow) => { const w = dayWord(m.day, flow); return w === 'Right away' ? w : w + ', ' + clock(m.hour); };
export const count = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;

/* ---------- the files ---------- */
const enc = new TextEncoder();
const CRC = (() => { const t = new Uint32Array(256); for (let i = 0; i < 256; i++) { let c = i; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[i] = c >>> 0; } return t; })();
export function crc32(b) { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
/* a plain zip, nothing squeezed: files = [{name, data: string | Uint8Array}] */
export function zip(files) {
  const chunks = [], dir = []; let at = 0;
  const u = (n, v) => { const a = new Uint8Array(n); for (let i = 0; i < n; i++) a[i] = (v >>> (8 * i)) & 255; return a; }, put = (...a) => a.forEach((x) => { chunks.push(x); at += x.length; });
  for (const f of files) {
    const d = typeof f.data === 'string' ? enc.encode(f.data) : f.data, nm = enc.encode(f.name), crc = crc32(d), off = at;
    const mid = [u(2, 20), u(2, 0x800), u(2, 0), u(2, 0), u(2, 0x21), u(4, crc), u(4, d.length), u(4, d.length), u(2, nm.length), u(2, 0)];
    put(u(4, 0x04034b50), ...mid, nm, d); dir.push([mid, nm, off]);
  }
  const start = at;
  for (const [mid, nm, off] of dir) put(u(4, 0x02014b50), u(2, 20), ...mid, u(2, 0), u(2, 0), u(2, 0), u(4, 0), u(4, off), nm);
  const size = at - start; put(u(4, 0x06054b50), u(2, 0), u(2, 0), u(2, dir.length), u(2, dir.length), u(4, size), u(4, start), u(2, 0));
  const out = new Uint8Array(at); let p = 0; for (const x of chunks) { out.set(x, p); p += x.length; } return out;
}
export function b64(bytes) { let s = ''; for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 32768)); return btoa(s); }
const wrap76 = (s) => s.replace(/.{76}/g, '$&\r\n');
const h64 = (s) => (/^[\x20-\x7e]*$/.test(s) ? s : '=?utf-8?B?' + b64(enc.encode(s)) + '?=');
/* one email as a draft file: Mail and Outlook open it, he adds the person and presses send */
export function eml(msg, shop, images, o = {}) {
  const S = fill(shop), B = 'olymail-b1', A = 'olymail-a1', html = renderEmail(msg, shop, { ...o, platform: 'plain', hero: 'cid:hero', logo: 'cid:logo', photo: (b) => 'cid:' + b._cid });
  const part = (type, s) => `Content-Type: ${type}; charset=utf-8\r\nContent-Transfer-Encoding: base64\r\n\r\n${wrap76(b64(enc.encode(s)))}\r\n`;
  const clean = (s) => String(s).replace(/[\r\n]+/g, ' ');
  return [`From: ${h64(clean(S.name).replace(/["<>]/g, ''))} <${clean(S.email).replace(/[<>\s]/g, '')}>`, 'To: ', `Subject: ${h64(clean(sub(msg.subject, shop, '[first name]')))}`, 'X-Unsent: 1', 'MIME-Version: 1.0', `Content-Type: multipart/related; boundary="${B}"`, '',
    `--${B}`, `Content-Type: multipart/alternative; boundary="${A}"`, '', `--${A}`, part('text/plain', renderPlain(msg, shop, { platform: 'plain' })) + `--${A}`, part('text/html', html) + `--${A}--`, '',
    ...images.flatMap((m) => [`--${B}`, `Content-Type: ${m.type}; name="${m.file}"`, 'Content-Transfer-Encoding: base64', `Content-ID: <${m.cid}>`, `Content-Disposition: inline; filename="${m.file}"`, '', wrap76(b64(m.data))]), `--${B}--`, ''].join('\r\n');
}
const csv = (rows) => rows.map((r) => r.map((v) => { v = String(v == null ? '' : v); if (/^[=+\-@]/.test(v)) v = "'" + v; return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }).join(',')).join('\r\n') + '\r\n';
export const slug = (s) => String(s).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40) || 'shop';

export const consentWords = (shop) => `I agree to get marketing texts from ${fill(shop).name} at the number I gave. Agreeing is not a condition of buying anything. Message and data rates may apply. Reply STOP to opt out, HELP for help.`;
export function setupText(shop, plan, o = {}) {
  const S = fill(shop), pf = PLATFORMS[o.platform || 'mailchimp'], mails = plan.some((p) => p.msgs.some((m) => m.kind === 'email')), texts = plan.some((p) => p.msgs.some((m) => m.kind === 'text'));
  return [`${S.name}: EMAIL AND TEXT CAMPAIGNS`, o.sample ? 'SAMPLE. Some details are placeholders. Do not send.' : 'Draft for approval. Nothing has been sent.', '',
    'WHAT IS IN HERE', ...plan.map((p) => `- ${p.name}: ${count(p.msgs.filter((m) => m.kind === 'email').length, 'email')}, ${count(p.msgs.filter((m) => m.kind === 'text').length, 'text')}. For: ${p.who}. ${p.stop}.`), '',
    'proof.html      every message on one page. Send this to the client and wait for a yes.', 'schedule.csv    what goes out on which day', mails ? `<flow>/*.html    the emails, ready to paste into ${pf.name === 'By hand' ? 'a mail service' : pf.name}\n<flow>/*.eml     the same emails as drafts for Mail or Outlook\n<flow>/*.txt     the same words without design\nimages/          the pictures the emails use` : '', texts ? 'texts.csv       the texts, with their length' : '', '',
    ...(mails ? ['TO SWITCH THE EMAILS ON', pf.unsub ? `1. In ${pf.name}, make an automation for each flow and paste the .html file in as custom code.` : '1. Open an .eml file, add one person, change [first name], and send. For more than a few people, use a mail service: it handles opt-outs for you.', '2. Upload the picture from images/ and use its web address in the email.', '3. Verify the sending domain (SPF, DKIM and DMARC). Without it, mail lands in spam.', '4. Send a test to yourself. Read it on a phone. Tap every button.', '5. Set the stop rule of each flow (see above), then switch it on.', ''] : []),
    'THE RULES (US, plain words, not legal advice)', '- Emails: true sender, honest subject, say it is an ad, a postal address, a working way out. Take people off within 10 business days. (FTC, CAN-SPAM guide)', ...(texts ? ['- Texts: only to people who agreed in writing to get marketing texts. Keep the proof. Honor STOP, and any other clear no, within 10 business days.', '- Texts only from 8 am to 8 pm where the person lives. Federal rules say 9 pm, but some states, Maryland among them, stop at 8.', '- US phone companies ask businesses to register before texting from software (10DLC). Your text service does it with you, and charges for it.', '', 'WORDS FOR THE SIGN-UP FORM (the box must start empty)', consentWords(shop)] : []),
    ...(shop.trade === 'dentist' || shop.trade === 'medspa' ? ['', '- Health: never put a treatment or a condition in an email or text. If the business is under HIPAA, it may need written permission before marketing to patients, and a signed agreement with the mail service.'] : []), ...(shop.trade === 'law' ? ['', '- Lawyers: state bar rules on advertising and on contacting people apply. The lawyer must approve every message.'] : []), ''].join('\n');
}
export function scheduleCsv(plan, shop) { return csv([['flow', 'step', 'day', 'time (their time)', 'type', 'subject or text', 'goes to', 'stops'], ...plan.flatMap((p) => p.msgs.map((m, i) => [p.name, i + 1, m.day, dayWord(m.day, p.id) === 'Right away' ? 'right away' : clock(m.hour), m.kind, m.kind === 'email' ? sub(m.subject, shop, '[first name]') : textOut(m, shop), p.who, p.stop]))]); }
export function textsCsv(plan, shop, platform) { return csv([['flow', 'step', 'day', 'time (their time)', 'text', 'letters', 'parts'], ...plan.flatMap((p) => p.msgs.map((m, i) => { if (m.kind !== 'text') return null; const t = textOut(m, shop, { platform }), q = parts(textOut(m, shop, { first: 'Samantha' })); return [p.name, i + 1, m.day, dayWord(m.day, p.id) === 'Right away' ? 'right away' : clock(m.hour), t, q.chars, q.parts]; }).filter(Boolean))]); }
/* the page the client reads and says yes to */
export function proofHtml(plan, shop, o = {}) {
  const S = fill(shop), K = LOOKS[shop.trade], acc = readable(shop.color || K.accent);
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${esc(S.name)}: campaigns to approve</title><style>
body{margin:0;background:#fff;color:#1b1d22;font:16px/1.55 'Avenir Next','Segoe UI',Helvetica,Arial,sans-serif}main{max-width:760px;margin:0 auto;padding:32px 20px 64px}h1{font-size:34px;line-height:1.1;letter-spacing:-.02em;margin:0 0 8px}h2{font-size:24px;letter-spacing:-.01em;margin:56px 0 4px;color:${acc}}h3{font-size:16px;margin:32px 0 8px}p{margin:0 0 8px}.m{color:#565b66}
.f{width:100%;border:1px solid #d9dce3;border-radius:8px;display:block}.t{background:#eceef2;border-radius:18px;padding:12px 16px;max-width:380px}.ok{margin-top:48px;border-top:2px solid #1b1d22;padding-top:16px}.ok p{margin:0 0 28px}@media print{main{padding:0}h2{margin-top:0}h2~h2{break-before:page}h2,h3,h3+p{break-after:avoid}.t,.ok{break-inside:avoid}.w{break-inside:avoid;overflow:hidden;height:calc(var(--h,1100px)*.5)}.f{width:700px;transform:scale(.5);transform-origin:0 0}}</style></head><body><main>
<h1>${esc(S.name)}: your campaigns</h1><p class="m">${o.sample ? 'Sample. Some details are placeholders. ' : ''}Drafts. Nothing has been sent. Read each one, then approve or change it at the end.</p>
${plan.map((p) => `<h2>${esc(p.name)}</h2><p class="m">For: ${esc(p.who)}. ${esc(p.stop)}.</p>${p.msgs.map((m, i) => `<h3>${i + 1}. ${m.kind === 'email' ? 'Email' : 'Text'}, ${when(m, p.id).toLowerCase()}</h3>` + (m.kind === 'email' ? `<p><strong>${esc(sub(m.subject, shop, PREVIEW_FIRST))}</strong><br><span class="m">${esc(sub(m.pre, shop, PREVIEW_FIRST))}</span></p>${o.frame ? o.frame(p, m, i) : ''}` : `<p class="t">${esc(textOut(m, shop, { first: PREVIEW_FIRST }))}</p>`)).join('')}`).join('')}
<div class="ok"><p><strong>Approve</strong></p><p>I have read these messages. They are true for my business, and they may be sent to people who agreed to hear from us.</p><p>Name ______________________________ &nbsp; Date ________________</p><p>Changes _______________________________________________________</p></div></main></body></html>`;
}
/* an email inside the approval page: as tall as its content, smaller on paper */
export const frameHtml = (html) => `<div class="w"><iframe class="f" title="Email" style="height:1100px" srcdoc="${esc(html)}" onload="try{var h=this.contentDocument.documentElement.scrollHeight+'px';this.style.height=h;this.parentNode.style.setProperty('--h',h)}catch(e){}"></iframe></div>`;
/* one plan entry per flow; `edits` holds his own versions */
export function planFor(shop, ids) {
  const base = flowsOf(shop.trade);
  return ids.flatMap((id) => (id === 'seasonal' ? SEASONS : [id])).filter((id) => base[id]).map((id) => { const f = FLOWS.find((x) => x.id === id) || FLOWS.find((x) => x.id === 'seasonal'); return { id, name: SEASONS.includes(id) ? 'Seasonal: ' + id : f.name, who: f.who, stop: f.stop, msgs: (shop.edits || {})[id] || base[id] }; });
}
/* every file of the pack. pic(trade, flow, colour) -> Uint8Array (JPG) or {data, ext, type} comes from the page (canvas) or the command line (a browser) */
export async function pack(shop, ids, o = {}) {
  const plan = planFor(shop, ids), files = [], platform = o.platform || 'mailchimp', S = fill(shop), root = slug(S.name) + '-campaigns/', add = (n, d) => files.push({ name: root + n, data: d }), hero = {};
  const dataUrl = (u) => { const m = /^data:([^;]+);base64,(.*)$/.exec(u || ''); if (!m) return null; const s = atob(m[2]), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); return { type: m[1], data: a, ext: m[1] === 'image/png' ? 'png' : 'jpg' }; };
  const logo = dataUrl(shop.logo); if (logo) add('images/logo.' + logo.ext, logo.data);
  for (const p of plan) {
    if (p.msgs.some((m) => m.kind === 'email')) { const got = await o.pic(shop.trade, p.id, shop.color); hero[p.id] = got.ext ? got : { data: got, ext: 'jpg', type: 'image/jpeg' }; add(`images/${p.id}.${hero[p.id].ext}`, hero[p.id].data); }
    let n = 0;
    p.msgs.forEach((m0) => {
      n++; const m = clone(m0), nm = `${p.id}/${n}-${m.kind === 'email' ? 'email' : 'text'}-day-${m.day}`;
      if (m.kind === 'text') { add(nm + '.txt', textOut(m, shop, { platform }) + '\n'); return; }
      const im = [{ cid: 'hero', file: p.id + '.' + hero[p.id].ext, type: hero[p.id].type, data: hero[p.id].data }]; if (logo) im.push({ cid: 'logo', file: 'logo.' + logo.ext, type: logo.type, data: logo.data });
      m.blocks.forEach((b, i) => { const d = b.type === 'photo' && dataUrl(b.src); if (d) { b._file = `${p.id}-${n}-${i}.${d.ext}`; b._cid = 'ph' + i; add('images/' + b._file, d.data); im.push({ cid: b._cid, file: b._file, type: d.type, data: d.data }); } });
      add(nm + '.html', renderEmail(m, shop, { platform, hero: `../images/${p.id}.${hero[p.id].ext}`, logo: logo && '../images/logo.' + logo.ext, photo: (b) => '../images/' + b._file }));
      add(nm + '.txt', `Subject: ${sub(m.subject, shop, PLATFORMS[platform].first)}\nPreview: ${sub(m.pre, shop, PLATFORMS[platform].first)}\n\n` + renderPlain(m, shop, { platform })); add(nm + '.eml', eml(m, shop, im));
    });
  }
  add('schedule.csv', scheduleCsv(plan, shop)); if (plan.some((p) => p.msgs.some((m) => m.kind === 'text'))) add('texts.csv', textsCsv(plan, shop, platform));
  add('START-HERE.txt', setupText(shop, plan, { platform, sample: o.sample }));
  add('proof.html', proofHtml(plan, shop, { sample: o.sample, frame: (p, m) => { const h = renderEmail(m, shop, { first: PREVIEW_FIRST, hero: `images/${p.id}.${hero[p.id].ext}`, photo: (b) => b.src }); return frameHtml(h); } }));
  return files;
}
