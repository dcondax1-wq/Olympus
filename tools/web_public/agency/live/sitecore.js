// THE FINISHED SITE (dress rehearsal, 2026-12-27): one client file -> the whole website, in the very look of the draft the shop said yes to.
// Pure: no page, no network. Used by live/ on his phone and by node (agency/golive/cli.mjs) on the computer; the looks are written by
// agency/nightly/export.py from agency/nightly/looks.py. Nothing is invented: a fact nobody gave shows as an open place in the preview and is
// left out of the live site; build() refuses the live site while something it needs is missing. tests/test_agency_golive.py
import { parseHours, clock, DAYS, phoneDigits, emailOk, needsProof, slug } from '../intake/intakecore.js?v=2';
import { flagHome, flagMissing, flagClaims, FLAG_SUB } from './flagcore.js?v=1';

export const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const LONG = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const PLACE_LOOKS = { asks: ['first', 'second'], comb: ['second'], table: ['first', 'second'], poster: ['first', 'second'], dial: ['second'], 'dash-claret': ['second'], swatch: ['second'], seasons: ['second'] };   // pictures in the look itself that a photo of theirs can take over
export const PLACE_NAMES = { first: 'the big picture at the top', second: 'the picture lower on the first page' };

/** plumber, "Heating and cooling", "auto repair" ... -> the look's trade, or '' (then the 12-look site maker does it) */
export function tradeOf(t) {
  t = String(t || '').toLowerCase();
  for (const [re, k] of [[/dentist|dental|orthodont/, 'dental'], [/barber/, 'barber'], [/\bhair|salon/, 'salon'], [/restaurant|diner|pizz|bistro|grill|\bfood/, 'restaurant'], [/roof/, 'roofing'], [/heat|cool|hvac|air cond|furnace/, 'hvac'], [/plumb|drain/, 'plumbing'], [/electric/, 'electrical'], [/paint/, 'painting'], [/landscap|lawn|garden|yard/, 'landscaping'], [/auto|mechanic|car repair/, 'auto'], [/remodel|contractor|kitchen|build|handyman/, 'remodel']]) if (re.test(t)) return k;
  return '';
}
/** which look this client gets: the one of their draft, else the first one of their trade */
export function lookOf(it, words) {
  const trade = tradeOf(it.trade), w = words.trades[trade]; if (!w) return null;
  const s = it.site || {}; if ((w.flags || []).includes(s.look)) return { trade, look: s.look, seed: 0 };                          // a flagship draft
  return { trade, look: w.looks.includes(s.look) ? s.look : w.looks[0], seed: Math.abs(parseInt(s.seed, 10) || 0) % 6 };
}
export const placesOf = (look) => PLACE_LOOKS[look] || [];

/** hours for every day of the week (a day nobody mentioned is not known, and never shown as closed) */
export const allDays = (h) => { const r = parseHours(h); return !!r && r.every((d) => d.always || d.closed || d.open); };
/** what still has to come before it can go live, in plain words */
export function missing(it) {
  const m = [];
  if (!it.name) m.push('the business name'); if (!phoneDigits(it.phone)) m.push('the phone number'); if (!emailOk(it.email)) m.push('the email where messages should arrive');
  if (!it.town) m.push('the town'); if (!it.services || !it.services.length) m.push('the services'); if (!allDays(it.hours)) m.push(parseHours(it.hours) ? 'the opening hours for every day' : 'the opening hours'); if (!it.domain) m.push('the web address');
  return m;
}
export const niceToHave = (it, photos = []) => [!photos.length && 'photos of their own work', !it.about && 'two or three sentences about them', !(it.areas || []).length && 'the towns they serve'].filter(Boolean);

function hoursHtml(it) {
  const r = parseHours(it.hours); if (!r) return '';
  const row = (d) => (d.always ? 'Open 24 hours' : d.closed ? 'Closed' : !d.open ? 'Not known yet' : `${clock(d.open)} to ${clock(d.close)}`);
  return '<table class="hours" data-f="hours">' + r.map((d, i) => `<tr><td>${LONG[i]}</td><td>${row(d)}</td></tr>`).join('') + '</table>';
}
/** "Monday to Friday 7 am to 5 pm" lines for the question */
function hoursLine(it) {
  const r = parseHours(it.hours); if (!r) return ''; const out = [];
  for (let i = 0; i < 7;) { let j = i; const k = (d) => (d.always ? 'day and night' : d.closed || !d.open ? '' : `${clock(d.open)} to ${clock(d.close)}`); while (j < 6 && k(r[j + 1]) === k(r[i])) j++; if (k(r[i])) out.push(`${LONG[i]}${j > i ? (j === i + 1 ? ' and ' : ' to ') + LONG[j] : ''}, ${k(r[i])}`); i = j + 1; }
  return out.length ? out.join('. ') + '.' : '';
}
const andList = (xs) => (xs.length < 2 ? xs.join('') : xs.slice(0, -1).join(', ') + ' and ' + xs[xs.length - 1]);

const CSS = `
.sub{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px 28px;padding:18px 0}.sub>a{font:700 clamp(20px,2vw,27px)/1.1 var(--d);text-decoration:none;padding:10px 0;max-width:22ch}.sub nav{display:flex;flex-wrap:wrap;gap:0 22px}.sub nav a{text-decoration:none;font-weight:500;padding:11px 0;min-height:44px}.sub nav a[aria-current]{box-shadow:inset 0 -3px var(--hot)}
.pg{padding:clamp(28px,5vw,72px) 0 clamp(56px,8vw,112px)}.pg h1{font-size:clamp(40px,6.4vw,92px);max-width:14ch;margin-bottom:clamp(24px,3vw,44px);font-weight:inherit}.pg h1,.pg h2{font-weight:var(--pw,700)}.pg h2{font-size:clamp(26px,3vw,42px);margin:44px 0 14px;max-width:24ch}.pg p{max-width:60ch;margin-bottom:16px;font-size:18px}
.pl{list-style:none;padding:0;display:grid;gap:0}.pl li{padding:26px 0;border-top:1px solid color-mix(in srgb,var(--ink) 26%,transparent);display:grid;gap:8px}.pl h2{margin:0}.pl p{margin:0}
.fm{display:grid;gap:16px;max-width:560px}.fm label{font-weight:600;display:grid;gap:6px}.fm input,.fm textarea{font:400 17px/1.4 var(--t);color:var(--ink);background:color-mix(in srgb,var(--ink) 6%,var(--bg));border:1px solid color-mix(in srgb,var(--ink) 55%,transparent);border-radius:8px;padding:13px;min-height:50px;width:100%}.fm textarea{min-height:130px}.fm button{border:0;justify-self:start}.fm .hp{position:absolute;left:-9999px}
.cols{display:grid;gap:44px}.gal{display:grid;gap:14px;margin-top:36px}.gal img{width:100%;aspect-ratio:3/2;object-fit:cover}.quote{margin:0 0 22px;font-size:20px;line-height:1.45}.quote footer{font-size:15px;margin-top:8px;opacity:.85}
.foot{padding:36px 0 40px;border-top:1px solid color-mix(in srgb,var(--ink) 18%,transparent);font-size:16px}.foot .w{display:grid;gap:10px}.foot nav{display:flex;flex-wrap:wrap;gap:0 20px}.foot nav a,.ad a{display:inline-flex;align-items:center;min-height:44px}.tellnow{background:var(--hot);color:var(--on);font-weight:700;text-align:center;padding:12px 16px;position:relative;z-index:9}.logo{max-height:52px;width:auto}
.hero .top.links nav{display:none}@media(min-width:900px){.hero .top.links nav{display:flex}.cols{grid-template-columns:1fr 1fr;gap:72px}.gal{grid-template-columns:repeat(3,1fr)}.gal.n1{grid-template-columns:1fr}.gal.n1 img{aspect-ratio:2/1}.gal.n2,.gal.n4{grid-template-columns:1fr 1fr}.pl li{grid-template-columns:5fr 7fr;gap:28px}}
`;

/** Build it. it = the client file; tpl = looks/<look>-<trade>.json; words = looks/words.json
 *  o: {live, photos: [{src, alt, place}], logo, kit, today}. kit = where the look's pictures and letters lie, as the page sees it.
 *  -> {files: {path: text}, kit: [the kit files it uses], missing, look} */
export function build(it, tpl, words, o = {}) {
  const live = !!o.live, L = lookOf(it, words), W = words.trades[L.trade], S = it.site || {}, kit = o.kit || '', miss = missing(it);
  if (L.look === 'table' && !(o.photos || []).some((p) => p && p.src)) miss.push('a photo of their own room');      // the example room is somebody else's
  // a draft in a flagship look (agency/nightly/flag.py): the finished site must be that look, never quietly an older one
  if (/-/.test(S.look || '') && L.look !== S.look) throw new Error(`The draft they said yes to has the look ${S.look}. The finished site in that look is not there yet for this trade, and another look would not be what they said yes to.`);
  const FL = !!tpl.scene; if (FL) miss.push(...flagMissing(it, tpl));
  if (live && it.sample) throw new Error('This is a made-up example. It can never be built as a live site.');
  if (live && miss.length) throw new Error('Not ready to go live. Still missing: ' + miss.join(', ') + '.');
  const claims = live ? needsProof([it.tagline, S.headline, it.about, ...(it.services || []).flat(), ...(S.words || []).map((x) => x[1]), ...flagClaims(S)].filter(Boolean).join(' ')) : [];
  if (claims.length && !S.proof_ok) throw new Error(`Check first and tick it: the text says "${claims[0].trim()}".`);
  const d10 = phoneDigits(it.phone), phone = it.phone || 'your number', used = new Set(), photos = (o.photos || []).filter((p) => p && p.src), at = (pl) => photos.find((p) => p.place === pl), places = placesOf(L.look);
  let rest = photos.filter((p) => !places.includes(p.place)); const taken = Object.fromEntries(places.map((p) => [p, at(p)]));
  if (places.includes('first') && L.look === 'table' && !taken.first && rest.length) { taken.first = rest[0]; rest = rest.slice(1); }
  if (places.includes('second') && !taken.second && rest.length > (W.visit ? 0 : 1)) { taken.second = rest[0]; rest = rest.slice(1); }
  const v = L.seed, root = tpl.roots[v], where = [it.town, it.state].filter(Boolean).join(', '), towns = (it.areas || []).filter((t) => t.toLowerCase() !== String(it.town).toLowerCase());
  const plumbHeat = L.trade === 'hvac' && /plumb/i.test(it.name), one = S.one ? S.one : plumbHeat ? 'Plumbing and heating' : W.one;
  const svc = (it.services && it.services.length ? it.services : plumbHeat ? W.services.slice(0, 2).concat(words.trades.plumbing.services.slice(0, 2)) : W.services);
  const k = (f) => { used.add(f); return kit + f; };
  const own = (p, cls, hero) => `<picture class="${cls || ''}"${p.place ? ` data-f="photo:${p.place}"` : ''}><img src="${esc(p.src)}" alt="${esc(p.alt || 'Work by ' + it.name)}" width="${p.w || 1200}" height="${p.h || 800}" ${hero ? 'fetchpriority="high"' : 'loading="lazy" decoding="async"'}></picture>`;
  const alt = (a) => { a = a.replace(/^Example picture[:.]?\s*/, '').replace(/^A photo of your own work goes here$/, ''); return a.charAt(0).toUpperCase() + a.slice(1); };
  let heroes = 0;
  const pic = (n, a, cls, hero) => { const pl = places.includes('first') && hero === '1' && !heroes++ ? 'first' : ''; if (pl && taken.first) return own({ ...taken.first, place: 'first' }, cls, true);
    return `<picture class="${cls}"${pl ? ' data-f="photo:first"' : ''}><source media="(max-aspect-ratio: 4/5)" srcset="${k(`img/${n}-p.webp`)}" width="720" height="1200"><img src="${k(`img/${n}-w.webp`)}" width="1440" height="900" alt="${alt(a)}" ${hero === '1' ? 'fetchpriority="high"' : 'loading="lazy" decoding="async"'}></picture>`; };
  let flats = 0;
  const flat = (n, a) => { const sec = places.includes('second') && !flats++; if (sec && taken.second) { const p = taken.second; return `<img data-f="photo:second" src="${esc(p.src)}" alt="${esc(p.alt || 'Work by ' + it.name)}" width="${p.w || 1200}" height="${p.h || 800}" loading="lazy" decoding="async">`; }
    if (live && W.visit) return '';                                     // people come here: a room that is not theirs would be a lie
    return `<img${sec ? ' data-f="photo:second"' : ''} src="${k(`img/${n}-w.webp`)}" width="1440" height="900" alt="${alt(a)}" loading="lazy" decoding="async">`; };
  const open = (t, st = '') => (live ? '' : `<p class="slot"${st ? ` style="${st}"` : ''}>${esc(t)}</p>`);
  const reviews = (S.reviews || []).slice(0, 6), rv = reviews.map((r) => `<blockquote class="quote">${esc(r[0])}<footer>${esc(r[1])}</footer></blockquote>`).join('');
  let slots = 0;
  const slot = (st, t) => { if (/review/i.test(t)) return slots++ ? '' : rv ? `<div>${rv}</div>` : open('Your reviews go here, word for word, with a link to where people wrote them.', st); return open(t, st); };
  const hours = hoursHtml(it) || open('Hours go here. Tell us when you answer the phone.'), ol = hoursLine(it);
  const adr = [it.address, it.town, [it.state, it.zip].filter(Boolean).join(' ')].filter(Boolean).join(', '), map = it.address ? `<a href="https://www.google.com/maps/search/?api=1&amp;query=${encodeURIComponent(it.name + ', ' + adr)}" rel="noopener">${esc(adr)}</a>` : esc(adr);
  const faq = [...W.faq, W.visit ? ['Where are you?', `${it.address ? adr : 'In ' + it.town}.`] : ['Where do you work?', `In ${it.town}${towns.length ? ' and ' + andList(towns.slice(0, 11)) : ' and the towns around it'}. Not sure if you are too far out? Call and ask.`], ...(ol ? [['When are you open?', ol]] : [])];
  const gal = rest.length ? `<section data-f="gallery"><div class="w"><h2>${{ auto: 'From the shop', dental: 'The practice', restaurant: 'At the table' }[L.trade] || 'Our work'}</h2><div class="gal n${Math.min(rest.length, 9)}">${rest.map((p) => `<img src="${esc(p.src)}" alt="${esc(p.alt || 'Work by ' + it.name)}" width="${p.w || 1200}" height="${p.h || 800}" loading="lazy" decoding="async"${p.place ? ` data-f="photo:${p.place}"` : ''}>`).join('')}</div></div></section>` : '';
  const near = W.visit ? `<p style="max-width:44ch" data-f="areas">You find us at<br><span class="ad">${map}</span></p>` : `<p style="max-width:44ch" data-f="areas">We work in ${esc(it.town)}${towns.length ? ', ' + esc(towns.slice(0, 11).join(', ')) : ''} and close by.</p>`;
  const V = { name: esc(it.name), town: esc(it.town), state: esc(it.state), phone10: d10, phone: esc(phone), one: esc(one), near, hours, gallery: gal, menu: live ? 'Ask us on the phone what is good today.' : esc(W.price || ''), services: svc.map((s) => `<li><h3>${esc(s[0])}</h3>${s[1] ? `<p>${esc(s[1])}</p>` : ''}</li>`).join(''), faq: faq.map(([q, a], i) => `<details${i ? '' : ' open'}><summary>${esc(q)}</summary><p>${esc(a)}</p></details>`).join('') };
  const F = { pic, flat, slot, h1: (t) => (S.headline ? esc(S.headline) : t), fit: (lo, hi, per) => { const w = it.name.split(/\s+/); return `min(clamp(${lo}px,${Math.min(26, per / Math.max(5, ...w.map((x) => x.length))).toFixed(2)}vw,${hi}px),${Math.round(66 / Math.min(5, Math.max(2, w.length)))}svh)`; } };
  const fill = (t) => t.replace(/\[\[if:nophoto\]\]([\s\S]*?)\[\[\/if\]\]/g, (_, x) => (live || photos.length ? '' : x)).replace(/\[\[if:nofirst\]\]([\s\S]*?)\[\[\/if\]\]/g, (_, x) => (taken.first ? '' : x)).replace('<div class="hero">', (h) => (L.look === 'table' && taken.first ? '<div class="hero" style="--dim:.9">' : h)).replace(/\[\[(\w+)(?::([^\]]*))?\]\]/g, (m, n, a) => (a !== undefined && F[n] ? F[n](...a.split('|')) : n in V ? V[n] : m)).replace(/\[\[h1\|([\s\S]*?)\]\]/g, (_, t) => F.h1(t));
  const css = FL ? tpl.faces.replace(/\[\[k:([^\]]+)\]\]/g, (_, f) => k(f)) + root + FLAG_SUB + CSS : fill(tpl.css.replace('[[root]]', root)).replace(/url\(\.\.\/kit\/(fonts\/[\w-]+\.woff2)\)/g, (_, f) => `url(${k(f)})`) + CSS;
  const swaps = (S.words || []).filter((x) => x[0]).map(([a, b]) => [esc(a), esc(b)]);
  const reword = (h) => (swaps.length ? h.replace(/>([^<]+)</g, (m, t) => '>' + swaps.reduce((x, [a, b]) => x.split(a).join(b), t) + '<') : h);   // words between tags only, never inside one
  const dom = it.domain ? `https://${it.domain}/` : '', pages = [['index.html', 'Home'], ['services.html', 'Services'], ['about.html', 'About'], ...(rv ? [['reviews.html', 'Reviews']] : []), ['contact.html', 'Contact']];
  const nav = (cur) => pages.slice(cur === 'index.html' ? 1 : 0).map(([h, t]) => `<a href="${h}"${h === cur ? ' aria-current="page"' : ''}>${t}</a>`).join('');
  const call = d10 ? `<a class="call" href="tel:+1${d10}" data-f="phone">Call ${esc(phone)}</a>` : '';
  const foot = `<footer class="foot"><div class="w"><b>${esc(it.name)}</b><span class="ad" data-f="address">${map}</span><nav aria-label="All pages">${pages.map(([h, t]) => `<a href="${h}">${t}</a>`).join('')}<a href="privacy.html">Privacy</a></nav></div></footer>`;
  const says = S.notice && !(S.notice_until && o.today && o.today > S.notice_until) ? `<p class="tellnow" data-f="notice"${S.notice_until ? ` data-until="${esc(S.notice_until)}"` : ''}>${esc(S.notice)}</p>` : '';
  const until = says && S.notice_until ? "(function(){var n=document.querySelector('.tellnow'),d=new Date(),t=d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2);if(n&&t>n.dataset.until)n.remove()})();" : '';
  const ld = { '@context': 'https://schema.org', '@type': { plumbing: 'Plumber', hvac: 'HVACBusiness', electrical: 'Electrician', roofing: 'RoofingContractor', painting: 'HousePainter', auto: 'AutoRepair', remodel: 'GeneralContractor', dental: 'Dentist', salon: 'HairSalon', barber: 'HairSalon', restaurant: 'Restaurant' }[L.trade] || 'LocalBusiness', name: it.name, telephone: d10 ? '+1' + d10 : undefined, url: dom || undefined,
    address: { '@type': 'PostalAddress', streetAddress: it.address || undefined, addressLocality: it.town, addressRegion: it.state || undefined, postalCode: it.zip || undefined }, areaServed: [it.town, ...towns], openingHours: it.hours && parseHours(it.hours) ? it.hours.split(/;\s*/).filter((x) => !/off|closed/.test(x)) : undefined };
  const note = live ? '' : `<p class="note">Draft made for ${esc(it.name)}, not their official site yet.${it.sample ? ' This business is made up.' : ''}</p>`;
  const page = (file, title, desc, body, js = '', fl = null) => {
    const pre = tpl.fonts.map((f) => `<link rel="preload" as="font" type="font/woff2" href="${k(`fonts/${f}.woff2`)}" crossorigin>`).join('');
    const h = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
${live && file !== 'thanks.html' && file !== '404.html' ? '' : '<meta name="robots" content="noindex,nofollow,noarchive">'}<meta name="referrer" content="${live ? 'strict-origin-when-cross-origin' : 'no-referrer'}"><meta name="generator" content="agency-live ${L.look}">
<title>${esc(title)}</title><meta name="description" content="${esc(desc)}">${live && dom && file !== '404.html' ? `<link rel="canonical" href="${dom}${file === 'index.html' ? '' : file}">` : ''}<link rel="icon" href="favicon.svg" type="image/svg+xml">
${pre}${fl ? `${fl.head}<style>${tpl.faces.replace(/\[\[k:([^\]]+)\]\]/g, (_, f) => k(f))}${root}${fl.css}</style>` : `<style>${css}</style>`}${file === 'index.html' ? `<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, '\\u003c')}</script>` : ''}</head><body data-look="${L.look}">
${fl ? fl.body : `${note}${says}
<main>${body}</main>${foot}${d10 ? `<div class="bar">${call}</div>` : ''}`}
${js || until ? `<script>${js}${until}</script>` : ''}</body></html>
`; return reword(h); };
  const sub = (file, title, desc, body) => page(file, `${title}, ${it.name}`, desc, `<header class="sub w"><a href="index.html">${o.logo ? `<img class="logo" src="${esc(o.logo)}" alt="${esc(it.name)}">` : esc(it.name)}</a><nav aria-label="Page">${nav(file)}</nav></header><div class="pg w">${body}</div>`);
  const inTown = `${one} in ${where}`, files = {};
  const home = FL ? flagHome(it, tpl, { live, esc, k, svc, hours, hoursLine: ol, map, rv, second: taken.second, gal: gal.replace('<section', '<section class="fgal"'), towns, photos, phone, d10, foot, says, note, logo: o.logo || '', where: faq.find((q) => /^Where /.test(q[0]))[1] }) : null;
  const homeBody = FL ? '' : fill(tpl.bodies[tpl.bv[v]]).replace(/<header class="top">([\s\S]*?)<nav aria-label="Page">[\s\S]*?<\/nav>/, (_, b) => `<header class="top links">${o.logo && L.look !== 'poster' ? `<img class="logo" src="${esc(o.logo)}" alt="${esc(it.name)}">` : b}<nav aria-label="Page">${nav('index.html')}</nav>`)
    .replace('<ul class="srv">', '<ul class="srv" data-f="services">').replace(/<a class="big"/, '<a class="big" data-f="phone"').replace(/<section class="([^"]*)" id="call">/, '<section class="$1" id="call" data-f="call">');
  files['index.html'] = page('index.html', `${it.name}, ${inTown.charAt(0).toLowerCase() + inTown.slice(1)}`, it.tagline ? `${it.tagline}. ${it.name}, ${where}.` : `${it.name}: ${one.toLowerCase()} in ${where}. Call ${phone}.`, homeBody, tpl.js, home);
  files['services.html'] = sub('services.html', 'Services', `${andList(svc.map((s) => s[0]))} in ${where}.`, `<h1>What we do</h1><ul class="pl" data-f="services">${svc.map((s) => `<li><h2>${esc(s[0])}</h2><p>${esc(s[1] || '')}</p></li>`).join('')}</ul><p style="margin-top:36px">Not on the list? Call and ask.</p>${call}`);
  const about = String(it.about || '').split(/\n+/).filter(Boolean);
  files['about.html'] = sub('about.html', 'About', `About ${it.name} in ${where}.`, `<h1>About us</h1><div class="cols"><div data-f="about">${it.tagline ? `<p style="font-size:24px;line-height:1.35">${esc(it.tagline)}${/[.!?]$/.test(it.tagline) ? '' : '.'}</p>` : ''}${about.map((p) => `<p>${esc(p)}</p>`).join('') || open('Two or three sentences about you go here: who you are and how you work.') || `<p>${esc(it.name)} works in ${esc(where)}.</p>`}</div><div>${W.visit ? `<h2 style="margin-top:0">Where we are</h2><p class="ad" data-f="address">${map}</p>${towns.length ? `<p data-f="areas">People come to us from ${esc(andList([it.town, ...towns]))}.</p>` : ''}` : `<h2 style="margin-top:0">Where we work</h2><p data-f="areas">${esc(andList([it.town, ...towns]))}.</p>`}<h2>Hours</h2>${hours}</div></div>`);
  if (rv) files['reviews.html'] = sub('reviews.html', 'Reviews', `What customers wrote about ${it.name}.`, `<h1>What people wrote</h1>${rv}`);
  files['contact.html'] = sub('contact.html', 'Contact', `Call ${phone} or write to ${it.name} in ${where}.`, `<h1>Call or write</h1><div class="cols"><div><p>The phone is the fastest way.</p>${call}<h2>Hours</h2>${hours}<h2>Where</h2><p class="ad" data-f="address">${map}</p></div>
<form class="fm" name="contact" method="POST" action="${live ? '/thanks.html' : 'thanks.html'}"${live ? ' data-netlify="true" netlify-honeypot="website"' : ' onsubmit="return false"'}><input type="hidden" name="form-name" value="contact"><label class="hp" aria-hidden="true">Leave this empty<input name="website" tabindex="-1" autocomplete="off"></label>
<label>Your name<input name="name" autocomplete="name" required></label><label>Your phone or email<input name="reach" required></label><label>What do you need?<textarea name="message" required></textarea></label><button class="call" type="submit">Send message</button>${live ? '' : '<p class="fine">This form starts working when the site is live.</p>'}</form></div>`);
  files['privacy.html'] = sub('privacy.html', 'Privacy', `How ${it.name} handles what you send.`, `<h1>Privacy</h1><h2>What we collect</h2><p>Only what you send us: your name, how to reach you, and your message. The form is delivered to us by the company that hosts this website.</p><h2>What we use it for</h2><p>To answer you and to do the work you ask for. We do not sell your details.</p><h2>Cookies</h2><p>This website sets no cookies and has no ads or visitor tracking. The hosting company may keep short technical logs for security.</p><h2>Your choices</h2><p>Ask us what we hold about you, or ask us to delete it. The map link takes you to Google, and its own rules apply there.</p>`);
  files['thanks.html'] = sub('thanks.html', 'Thank you', 'Your message was sent.', `<h1>Thank you</h1><p>Your message is on its way. If it is urgent, call.</p>${call}`);
  files['404.html'] = sub('404.html', 'Not found', 'This page is not here.', `<h1>This page is not here</h1><p>It may have moved.</p><a class="call" href="index.html">Go to the first page</a>`).replace(/(href|src|srcset)="(?!https?:|tel:|data:|\/|#)([^"]+)"/g, live ? '$1="/$2"' : '$1="$2"').replace(/url\((?!data:|\/|"|%)/g, live ? 'url(/' : 'url(');
  const c = (/--hot:(#[0-9a-f]{6})/i.exec(root) || [0, '#2f5b49'])[1], onC = (/--on:(#[0-9a-f]{3,6})/i.exec(root) || [0, '#fff'])[1];
  files['favicon.svg'] = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="${c}"/><text x="32" y="44" font-family="Arial,sans-serif" font-size="36" font-weight="700" text-anchor="middle" fill="${onC}">${esc((it.name.match(/[A-Za-z0-9]/) || ['A'])[0].toUpperCase())}</text></svg>\n`;
  files['robots.txt'] = live ? `User-agent: *\nAllow: /\n${dom ? `Sitemap: ${dom}sitemap.xml\n` : ''}` : 'User-agent: *\nDisallow: /\n';
  if (live && dom) files['sitemap.xml'] = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${[...pages.map((x) => x[0]), 'privacy.html'].map((f) => `<url><loc>${esc(dom)}${f === 'index.html' ? '' : f}</loc></url>`).join('')}</urlset>\n`;
  files['_headers'] = `/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n  Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; form-action 'self'; frame-ancestors 'self'; base-uri 'self'\n${live ? '' : '  X-Robots-Tag: noindex\n'}`;
  return { files, kit: [...used].sort(), missing: miss, nice: niceToHave(it, photos), look: L.look, trade: L.trade, seed: v, slug: slug(it.name) };
}
/** which of the six colour sets a draft page wears (its published list does not say) */
export function seedOf(html, tpl) { const v = tpl.roots.findIndex((r, i) => html.includes(r) && html.includes((/\[\[h1\|([\s\S]*?)\]\]/.exec(tpl.bodies[tpl.bv[i]]) || [0, ''])[1])); return v < 0 ? 0 : v; }
