/* REVIEWS · the pure part (no page, no network): times, the monthly score, the climb, the link check, the wording rules, the text-back maths.
 * Wording rules read 2026-12-26: Google's review policy (support.google.com/contributionpolicy/answer/7400114) and the FTC reviews rule
 * (16 CFR 465, in force since 2024-10-21). Not legal advice. Times are ms, a review = {id, stars, name, text, at, src, repliedAt, reply}. */
export const H = 36e5, DAY = 24 * H, PROMISE_H = 48;
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const uid = () => Math.random().toString(36).slice(2, 9) + Date.now().toString(36).slice(-4);
export const month = t => { const d = new Date(t); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0'); };
export const monthName = ym => new Date(+ym.slice(0, 4), +ym.slice(5) - 1, 1).toLocaleDateString('en-US', { month: 'long', year: 'numeric' });
export const shiftMonth = (ym, n) => month(new Date(+ym.slice(0, 4), +ym.slice(5) - 1 + n, 15));
export const plural = (n, w, many) => n + ' ' + (n === 1 ? w : many || w + 's');
export function span(ms) { const h = Math.max(0, ms) / H; if (h < 1) return 'under an hour'; if (h < 24) return plural(Math.floor(h), 'hour'); const d = Math.floor(h / 24), r = Math.floor(h % 24); return plural(d, 'day') + (d < 4 && r ? ' ' + r + ' h' : ''); }
export const median = a => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };

export function waiting(list, now) { return list.filter(r => !r.repliedAt).sort((a, b) => a.at - b.at).map(r => ({ ...r, waited: now - r.at, left: PROMISE_H * H - (now - r.at) })); }
/* answered in time: a review still inside its 2 days is not counted either way */
export function answering(list, now) {
  const due = list.filter(r => r.repliedAt || now - r.at > PROMISE_H * H), inTime = due.filter(r => r.repliedAt && r.repliedAt - r.at <= PROMISE_H * H).length;
  return { due: due.length, inTime, pct: due.length ? inTime / due.length : null, median: median(list.filter(r => r.repliedAt).map(r => (r.repliedAt - r.at) / H)) };
}
/* The monthly score: ours, not Google's. A part with nothing entered is left out and named, never guessed. */
export function score(client, ym, now) {
  const all = client.reviews || [], list = all.filter(r => month(r.at) === ym), m = (client.months || {})[ym] || {}, a = answering(list, now);
  const jobs = +m.jobs || 0, asks = +m.asks || 0, avg = list.length ? list.reduce((s, r) => s + r.stars, 0) / list.length : null;
  const parts = [
    { id: 'answer', name: 'Answered in 2 days', max: 40, v: a.pct, say: a.due ? `${a.inTime} of ${a.due}` : '', need: 'no review is due an answer yet' },
    { id: 'ask', name: 'Customers asked', max: 30, v: jobs ? Math.min(1, asks / jobs) : null, say: jobs ? `${asks} of ${jobs}` : '', need: 'type in how many customers were served' },
    { id: 'fresh', name: 'New reviews', max: 20, v: jobs || list.length ? Math.min(1, list.length / 4) : null, say: `${list.length}, full marks at 4`, need: 'no review logged this month' },
    { id: 'stars', name: 'Average stars', max: 10, v: avg == null ? null : (avg - 1) / 4, say: avg == null ? '' : avg.toFixed(1), need: 'no review logged this month' }];
  const got = parts.filter(p => p.v != null), max = got.reduce((s, p) => s + p.max, 0);
  parts.forEach(p => { p.pts = p.v == null ? null : Math.round(p.v * p.max); });
  const total = max >= 50 ? Math.round(got.reduce((s, p) => s + p.v * p.max, 0) / max * 100) : null;
  const worst = got.filter(p => p.v < 1).sort((x, y) => (1 - y.v) * y.max - (1 - x.v) * x.max)[0];
  const next = !worst ? (got.length === 4 ? 'Full marks. Do the same next month.' : 'Fill in the missing part to see the whole score.')
    : { answer: 'Answer each new review within 2 days. It is the biggest part of the score.', ask: `Ask every customer. ${Math.max(0, jobs - asks)} left without being asked this month.`, fresh: 'Four new reviews a month keeps the page looking alive.', stars: 'Look at what the low reviews have in common and fix that one thing first.' }[worst.id];
  return { total, parts, next, n: list.length, avg, jobs, asks, median: a.median, answered: a, missing: parts.filter(p => p.v == null) };
}
/* how many 5-star reviews in a row lift an average: pure arithmetic, the best case */
export function climb(avg, count, target) {
  avg = +avg; count = Math.round(+count); target = +target;
  if (!(avg >= 1 && avg <= 5) || !(count > 0) || !(target > avg) || target >= 5) return null;
  return Math.ceil(count * (target - avg) / (5 - target) - 1e-9);
}
export function reviewLink(s) {
  s = String(s || '').trim();
  if (!s) return { ok: false, why: 'Paste the shop\'s Google review link.' };
  if (/^ChIJ[\w-]{15,}$/.test(s)) return { ok: true, url: 'https://search.google.com/local/writereview?placeid=' + s, note: 'Made from the Place ID.' };
  let u; try { u = new URL(/^https?:/i.test(s) ? s : 'https://' + s); } catch { return { ok: false, why: 'This is not a web address.' }; }
  if (u.protocol !== 'https:' || /[^\x20-\x7e]/.test(u.href)) return { ok: false, why: 'The link must start with https:// and hold plain letters only.' };
  const h = u.hostname.replace(/^www\./, '');
  if (/(^|\.)example(\.|$)/i.test(u.hostname) || /DEMO_|PLACE_ID/i.test(u.href)) return { ok: false, why: 'This is a placeholder, not a real shop\'s link.' };
  if (h === 'g.page' || h === 'maps.app.goo.gl') return { ok: true, url: u.href, note: 'Google\'s own short link.' };
  if (h === 'search.google.com' && u.pathname.startsWith('/local/writereview') && u.searchParams.get('placeid')) return { ok: true, url: u.href, note: 'Opens Google\'s "write a review" window.' };
  if (/(^|\.)google\.com$/.test(h)) return { ok: true, url: u.href, warn: 'A Google page, but maybe not the review window. Scan it once before you print.' };
  return { ok: true, url: u.href, warn: 'Not a Google link. Scan it once before you print.' };
}
/* the wording rules for asking: what Google or the FTC does not allow, in plain words */
const ASK = [
  [/\b(discount|coupon|gift ?card|free|reward|prize|raffle|drawing|giveaway|entered to win|percent off|\d+ ?% off|\$ ?\d+ off|cash ?back|credit toward)\b/i, 'Offers something for a review', 'Google does not allow any reward for a review, not even a small one.'],
  [/\b(5|five)[- ]?stars?\b|★{5}|\b(positive|good|great|glowing|nice|excellent) (google )?reviews?\b/i, 'Asks for a good review', 'Ask for an honest review. Asking for stars is steering the rating.'],
  [/\b(if|only if|when) (you('re| are| were)|everything (was|is)|it was) (happy|satisfied|pleased|great|perfect|good|100)|\b(happy|satisfied) with (us|our|the)[^.]*\breview|\benjoyed\b[^.]*\breview/i, 'Asks only happy customers', 'Ask everyone the same way. Picking only happy customers is against Google\'s rules.'],
  [/\b(unhappy|not happy|not satisfied|problem|less than|bad experience)\b[^.]*\b(call|contact|tell|email|text) us\b[^.]*\b(first|before|instead)\b|\bbefore (you )?(leav|post|writ)\w* a (bad|negative)/i, 'Steers unhappy customers away', 'You may give a phone number, but the review link has to be open to everyone.'],
  [/\b(mention|include|say|name)\b[^.]*\b(our|your) (technician|tech|stylist|barber|server|dentist|groomer|staff|name)|\bmention \w+ by name\b|\bcopy (and paste )?this\b/i, 'Tells them what to write', 'Google does not let a shop ask for certain words or a staff name.'],
  [/\b(before you leave|while you('re| are) (still )?here|must|required|have to leave)\b/i, 'Puts pressure on', 'Never make anyone write a review on the spot.'],
  [/\b(remove|change|edit|update|delete|take down) (your|the|that) (review|rating)/i, 'Asks to change a review', 'Fix the problem. Whether they change it is up to them.']];
export const checkAsk = t => ASK.filter(([re]) => re.test(t || '')).map(([re, title, why]) => ({ title, why, hit: (t.match(re) || [''])[0] }));

/* the same five in Spanish, for a shop with Spanish-speaking customers */
const ASKS_ES = (s, n, l) => [
  { id: 'say', name: 'Say it', when: 'As the job ends, to every customer', text: 'Gracias por elegirnos. Si tiene un minuto más tarde, una reseña honesta en Google ayuda a otras personas a encontrarnos. El código de esta tarjeta la abre.' },
  { id: 'text', name: 'Text it', when: 'The same day, only to a customer who agreed to texts', text: `Hola, soy ${s} de ${n}. Gracias por elegirnos hoy. ¿Nos dejaría una reseña honesta? ${l} Responda STOP y no le escribimos más.` },
  { id: 'mail', name: 'Email it', when: 'The next morning', text: `Asunto: ¿Cómo le fue?\n\nHola:\n\nGracias por elegir ${n}. ¿Les contaría a otras personas cómo le fue? Toma un minuto:\n${l}\n\nBuena o mala, leemos cada reseña.\n\n${s}\n${n}` },
  { id: 'bill', name: 'On the invoice', when: 'Printed on every invoice', text: `¿Cómo le fue? Deje una reseña honesta: ${l}` },
  { id: 'again', name: 'One reminder', when: 'Three days later, once, never twice', text: `Hola, otra vez ${s} de ${n}. Si todavía tiene un minuto para la reseña, este es el enlace: ${l} No le recordamos más. Responda STOP para no recibir mensajes.` }];
export const ASKS = c => {
  const s = c.owner || 'the owner', n = c.name || 'the shop', l = c.linkUrl || '[your review link]';
  if (c.lang === 'es') return ASKS_ES(c.owner || 'el equipo', n, c.linkUrl || '[enlace]');
  return [
    { id: 'say', name: 'Say it', when: 'As the job ends, to every customer', text: `Thanks for having us. If you have a minute later today, an honest Google review helps other people find us. The code on this card opens it.` },
    { id: 'text', name: 'Text it', when: 'The same day, only to a customer who agreed to texts', text: `Hi, it's ${s} from ${n}. Thank you for choosing us today. Could you leave an honest review? ${l} Reply STOP and we won't text again.` },
    { id: 'mail', name: 'Email it', when: 'The next morning', text: `Subject: How did we do?\n\nHi,\n\nThank you for choosing ${n}. Would you tell other people how it went? It takes about a minute:\n${l}\n\nGood or bad, we read every one.\n\n${s}\n${n}` },
    { id: 'bill', name: 'On the invoice', when: 'Printed on every invoice', text: `How did we do? Leave an honest review: ${l}` },
    { id: 'again', name: 'One reminder', when: 'Three days later, once, never twice', text: `Hi, ${s} from ${n} again. If you still have a minute for that review, here is the link: ${l} No more reminders after this. Reply STOP to opt out.` }];
};

/* ---- missed-call text-back */
export const PLAN = { id: 'textback', price: 199, monthly: 149, monthly_hard: 35 };   // only until offers/offers.json answers: the test holds the two together
const GSM = /^[\n\r !"#$%&'()*+,\-./0-9:;<=>?@A-Z_a-z¡£¤¥§¿ÄÅÆÇÉÑÖØÜßàäåæèéìñòöøùü^{}\\[\]~|€]*$/;
export function segments(t) {
  const plain = GSM.test(t), n = plain ? [...t].reduce((s, c) => s + ('^{}\\[]~|€'.includes(c) ? 2 : 1), 0) : t.length, one = plain ? 160 : 70, more = plain ? 153 : 67;
  return { n, plain, parts: n === 0 ? 0 : n <= one ? 1 : Math.ceil(n / more) };
}
export function pays(monthly, job, keepPct) { const keep = +job * (+keepPct / 100); return keep > 0 ? { keep, jobs: monthly / keep, year: Math.ceil(monthly * 12 / keep - 1e-9) } : null; }
export function lost(missed, never, close, job) { const v = [missed, never, close, job].map(Number); if (v.some(x => !(x > 0))) return null; const jobs = v[0] * 52 / 12 * v[1] / 100 * v[2] / 100; return { jobs, usd: jobs * v[3] }; }
/* the rules the phone service must follow: one plain answer for any missed call */
export function shouldText(call) {
  if (call.stop) return { send: false, why: 'They replied STOP before. Never text them again.' };
  if (call.hidden) return { send: false, why: 'The number is hidden, so there is nobody to text.' };
  if (call.landline) return { send: false, why: 'A landline cannot get texts. Call them back.' };
  if (call.answered) return { send: false, why: 'Someone picked up. No text.' };
  if (call.known) return { send: false, why: 'A supplier, a friend or staff. Keep them on the skip list.' };
  if (call.lastTextH != null && call.lastTextH < 24) return { send: false, why: 'They already got one in the last 24 hours. One is enough.' };
  if (call.emergency) return { send: true, why: 'Sent. It starts with the emergency number.', kind: 'emergency' };
  if (call.hour != null && (call.hour < 8 || call.hour >= 21)) return { send: true, why: 'Sent, with the night wording: they called just now, and it says when you open.', kind: 'night' };
  return { send: true, why: 'Sent within a few seconds of the missed call.', kind: 'day' };
}
const DO = { barber: 'What day works for a cut?', salon: 'What would you like done, and which day works?', cafe: 'What can we get ready for you?', bakery: 'What can we bake for you, and for which day?', restaurant: 'Is it a table or an order? Tell us the time and how many.', dentist: 'What time suits you for a call? Please keep health details for the call.', medspa: 'What time suits you for a call? Please keep health details for the call.', law: 'What time suits you for a call? Please keep the details for the call.', chiropractor: 'What time suits you for a call? Please keep health details for the call.', auto: 'What car is it and what is it doing?', groomer: 'Which pet, and which day works?', gym: 'Is it about joining or a class?', cleaner: 'What needs cleaning, and by when?', landscaper: 'What is the job and the street?', painter: 'What needs painting, and which town?' };
/* no a, i, o, u with an accent in these: phone texts do not carry them in the short alphabet and the message would cost double */
const DO_ES = { barber: '¿Qué fecha le conviene para el corte?', salon: '¿Qué desea hacerse y qué fecha le conviene?', cafe: '¿Qué le preparamos?', bakery: '¿Qué le horneamos y para qué fecha?', restaurant: '¿Es una mesa o un pedido, y para qué hora?', auto: '¿Qué carro es y qué le pasa?', groomer: '¿Qué mascota es y qué fecha le conviene?', gym: '¿Es para inscribirse o para una clase?', dentist: '¿A qué hora le llamamos? Deje los detalles de salud para la llamada.', medspa: '¿A qué hora le llamamos? Deje los detalles de salud para la llamada.', chiropractor: '¿A qué hora le llamamos? Deje los detalles de salud para la llamada.', law: '¿A qué hora le llamamos? Deje los detalles para la llamada.' };
export const question = t => DO[t] || 'What do you need done, and which town?';
export function textback(c, kind = 'day') {
  const n = c.name || 'the shop', q = question(c.trade);
  if (c.lang === 'es') { const e = DO_ES[c.trade] || '¿Qué necesita y en qué ciudad?', x = 'Responda STOP para no recibir mensajes.'; return kind === 'night' ? `Hola, somos ${n}. Ya cerramos por hoy. ${e} Le llamamos cuando abramos. ${x}` : kind === 'emergency' ? `Hola, somos ${n}. ¿Es una emergencia? Llame al ${c.emergency || c.phone || '[emergency number]'}. Si no: ${e} ${x}` : `Hola, somos ${n}. No pudimos contestar su llamada. ${e} Le llamamos enseguida. ${x}`; }
  if (kind === 'night') return `Hi, this is ${n}. Sorry we missed you, we're closed right now. ${q} We'll call you${c.opens ? ' after ' + c.opens : ' in the morning'}. Reply STOP to opt out.`;
  if (kind === 'emergency') return `Hi, this is ${n}. Sorry we missed you. Emergency? Call ${c.emergency || c.phone || '[emergency number]'} now. If not: ${q} Reply STOP to opt out.`;
  return `Hi, this is ${n}. Sorry we missed your call. ${q} We'll call you right back. Reply STOP to opt out.`;
}
/* a button for the shop's own website: one line of plain html, no script, no tracking */
export const siteButton = (url, color, lang) => `<a href="${esc(url)}" target="_blank" rel="noopener" style="display:inline-block;padding:14px 22px;border-radius:12px;background:${color};color:#fff;font:600 16px/1.2 system-ui,sans-serif;text-decoration:none">${lang === 'es' ? 'Deje una reseña en Google' : 'Leave us a Google review'}</a>`;
/* lenient: any client file the agency already makes ({name, trade, phone, city, chat.brand_color, review.{google_review_url, owner_name}}) */
export function fromIntake(j) {
  if (!j || typeof j !== 'object') return null;
  const b = j.business && typeof j.business === 'object' ? { ...j, ...j.business } : j, r = b.review || b.reviews || {}, name = b.name || b.business_name || (typeof b.business === 'string' ? b.business : '') || '';
  if (!name) return null;
  const s = (x, n = 90) => typeof x === 'string' ? x.slice(0, n) : '';
  return { name: s(name, 60), trade: tradeOf(s(b.trade || b.category || '')), phone: s(b.phone, 30), town: s(b.city || b.town, 60), owner: s(r.owner_name || b.owner || b.contact, 40), link: /DEMO_|\.example/.test(r.google_review_url || '') ? '' : s(r.google_review_url || r.link || b.google_review_url, 400), color: /^#[0-9a-f]{6}$/i.test((b.chat || {}).brand_color || b.brand_color || b.color || '') ? (b.chat || {}).brand_color || b.brand_color || b.color : '', emergency: s((b.chat || {}).emergency_phone, 30) };
}
export const TRADES = { plumber: 'Plumber', hvac: 'Heating and cooling', electrician: 'Electrician', roofer: 'Roofer', painter: 'Painter', contractor: 'Contractor', landscaper: 'Landscaper', cleaner: 'Cleaner', auto: 'Auto repair', barber: 'Barber', salon: 'Hair or beauty salon', groomer: 'Pet groomer', gym: 'Gym', cafe: 'Cafe', bakery: 'Bakery', restaurant: 'Restaurant', dentist: 'Dentist', chiropractor: 'Chiropractor', medspa: 'Med spa', law: 'Law office', other: 'Other' };
export function tradeOf(s) {
  s = String(s).toLowerCase(); if (TRADES[s]) return s;
  for (const [re, t] of [[/plumb|drain/, 'plumber'], [/hvac|heat|cool|air/, 'hvac'], [/electric/, 'electrician'], [/roof/, 'roofer'], [/paint/, 'painter'], [/build|contract|carpent|handy/, 'contractor'], [/land|lawn|garden|tree/, 'landscaper'], [/clean|wash/, 'cleaner'], [/auto|car|tire|mechanic/, 'auto'], [/barber/, 'barber'], [/salon|beauty|nail|hair/, 'salon'], [/pet|dog|groom/, 'groomer'], [/gym|fit/, 'gym'], [/cafe|coffee/, 'cafe'], [/bak/, 'bakery'], [/rest|food|pizza/, 'restaurant'], [/dent/, 'dentist'], [/chiro|physio/, 'chiropractor'], [/spa|massage/, 'medspa'], [/law|attorn/, 'law']]) if (re.test(s)) return t;
  return 'other';
}
/* Google's own export of a business profile ({reviews: [{starRating: 'FIVE', comment, createTime, reviewer: {displayName}, reviewReply: {comment, updateTime}}]}) */
export function fromGoogle(j) {
  const L = Array.isArray(j) ? j : j && Array.isArray(j.reviews) ? j.reviews : null, N = { ONE: 1, TWO: 2, THREE: 3, FOUR: 4, FIVE: 5 }; if (!L) return null;
  const out = L.map(r => { if (!r || typeof r !== 'object') return null; const stars = N[r.starRating] || +r.starRating, at = Date.parse(r.createTime), y = r.reviewReply && typeof r.reviewReply === 'object' ? r.reviewReply : null, ans = y ? Date.parse(y.updateTime) : NaN;
    if (!(stars >= 1 && stars <= 5) || !Number.isFinite(at)) return null; const who = r.reviewer || {};
    return { id: 'g' + String(r.reviewId || r.name || at + '-' + stars).replace(/[^\w-]/g, '').slice(-40), stars, name: who.isAnonymous ? '' : String(who.displayName || '').slice(0, 60), text: String(r.comment || '').split('\n\n(Translated by Google)')[0].slice(0, 4000), at, src: 'Google', repliedAt: y ? (Number.isFinite(ans) ? Math.max(ans, at) : at) : null, reply: y ? String(y.comment || '').slice(0, 4000) : '' }; }).filter(Boolean);
  return out.length ? out : null;
}
/* last months of the score, oldest first; a month with too little in it stays empty */
export const trend = (c, ym, now, n = 6) => Array.from({ length: n }, (_, i) => { const m = shiftMonth(ym, i - n + 1); return { ym: m, v: score(c, m, now).total }; });
/* every client with a review waiting, the most urgent first */
export const queue = (clients, now) => clients.map(c => ({ c, w: waiting(c.reviews || [], now) })).filter(x => x.w.length).sort((a, b) => a.w[0].left - b.w[0].left);
/* a weekday reminder for his own calendar, 9:40 in the morning, phone time */
export function ics(names, from) {
  const p = n => String(n).padStart(2, '0'), d = new Date(from), t = s => String(s).replace(/[\\;,]/g, m => '\\' + m).replace(/\n/g, '\\n'); do d.setDate(d.getDate() + 1); while (d.getDay() % 6 === 0);
  const day = d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()), fold = l => l.replace(/(.{70})(?=.)/g, '$1\r\n ');
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//reviews//EN', 'BEGIN:VEVENT', 'UID:reviews-check-' + day + '@phone', 'DTSTAMP:' + new Date(from).toISOString().replace(/[-:]|\.\d+/g, ''), `DTSTART:${day}T094000`, `DTEND:${day}T095000`, 'RRULE:FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR', 'SUMMARY:' + t('Check new Google reviews'), 'DESCRIPTION:' + t('Look at the Google page of: ' + names.join(', ') + '. Answer inside 2 days.'), 'BEGIN:VALARM', 'TRIGGER:PT0M', 'ACTION:DISPLAY', 'DESCRIPTION:' + t('Check new Google reviews'), 'END:VALARM', 'END:VEVENT', 'END:VCALENDAR', ''].map(fold).join('\r\n');
}
/* the phone's own store, cleaned: a broken or half file never breaks the page */
export function clean(d) {
  const out = { v: 1, agency: '', at: null, clients: [] }; if (!d || typeof d !== 'object') return out;
  out.agency = typeof d.agency === 'string' ? d.agency.slice(0, 60) : '';
  for (const c of Array.isArray(d.clients) ? d.clients : []) if (c && typeof c === 'object' && typeof c.name === 'string' && c.name.trim()) {
    const n = { look: '', color: '', headline: '', link: '', owner: '', phone: '', town: '', months: {}, rating: {}, tb: {}, ...c, id: String(c.id || uid()), trade: TRADES[c.trade] ? c.trade : 'other', lang: c.lang === 'es' ? 'es' : 'en' };
    if (!n.months || typeof n.months !== 'object') n.months = {}; if (!n.tb || typeof n.tb !== 'object') n.tb = {}; if (!n.rating || typeof n.rating !== 'object') n.rating = {};
    n.reviews = (Array.isArray(c.reviews) ? c.reviews : []).filter(r => r && Number.isFinite(r.at)).map(r => ({ id: String(r.id || uid()), stars: Math.min(5, Math.max(1, Math.round(+r.stars) || 5)), name: String(r.name || '').slice(0, 60), text: String(r.text || '').slice(0, 4000), at: r.at, src: String(r.src || 'Google').slice(0, 20), repliedAt: Number.isFinite(r.repliedAt) ? r.repliedAt : null, reply: String(r.reply || '').slice(0, 4000) }));
    out.clients.push(n);
  }
  out.at = out.clients.some(c => c.id === d.at) ? d.at : (out.clients[0] || {}).id || null;
  return out;
}
