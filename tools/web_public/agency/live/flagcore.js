// THE FLAGSHIP HOME PAGE of a paid site (flood, house, dash; 2026-12-27): the very draft they said yes to, with their own answers in it.
// Pure. Called by sitecore.js only; the templates are written by agency/nightly/export.py from agency/nightly/flag.py.
// A fact nobody gave: an open place in the preview, gone from the live site, or (flagMissing) a plain sentence that stops it. Never a made-up text.
import { parseHours, clock } from '../intake/intakecore.js?v=2';

export const OPEN = /\b(?:goes?|gets? put) here\b/i;
const row = (d, dash = ' to ') => (d.always ? 'Day and night' : d.closed || !d.open ? 'Closed' : `${clock(d.open)}${dash}${clock(d.close)}`);

/** what this look needs on top of the usual facts */
export function flagMissing(it, tpl) {
  const S = it.site || {}, m = [], ways = (S.ways || tpl.ways).map((x) => x[0]);
  if (tpl.scene === 'dash' && !it.address) m.push('the street address (people drive to a car shop)');
  if (S.license && !/\d/.test(S.license)) m.push('the number in the license line');
  if (!S.promises_ok) m.push(`their yes to what the page promises ("${[...ways, ...tpl.promises].join('", "')}")`);
  const open = [...(it.services || []).flat(), it.about, it.tagline, S.last, S.ways_head, ...(S.ways || []).flat(), ...(S.faq || []).flat()].filter((x) => OPEN.test(x || ''));
  for (const x of open) m.push(`their own words instead of "${/[^.!?]*\b(?:goes?|gets? put) here\b[^.!?]*/i.exec(x)[0].trim()}"`);
  return m;
}
/** everything the shop may have written itself, for the proof check */
export const flagClaims = (S) => [S.last, S.ways_head, S.one, ...(S.ways || []).flat(), ...(S.faq || []).flat(), ...(S.hero || []).flat(), ...(S.prices || []).flat()];

const half = (t) => { const w = t.split(/\s+/); if (w.length < 2) return [t, '']; let best = 1, d = 1e9; for (let i = 1; i < w.length; i++) { const x = Math.abs(w.slice(0, i).join(' ').length - w.slice(i).join(' ').length); if (x < d) { d = x; best = i; } } return [w.slice(0, best).join(' '), w.slice(best).join(' ')]; };

/** -> {css, head, body}; x = what sitecore already worked out: {live, esc, k, svc, services, hours, map, rv, gal, towns, photos, phone, d10, foot, says, note, logo} */
export function flagHome(it, tpl, x) {
  const { live, esc, k } = x, S = it.site || {}, sc = tpl.scene, wk = parseHours(it.hours), name = esc(it.name), open = (t) => (live ? '' : t);
  const li = (xs) => xs.map(([a, b]) => `<li><h3>${esc(a)}</h3>${b ? `<p>${esc(b)}</p>` : ''}</li>`).join('');
  const year = sc === 'house' && tpl.variant !== 'hot' && /cool|air condition|a\/c/i.test(x.svc.flat().join(' '));
  for (const f of tpl.files) k(f); if (year) for (const f of ['july-tall', 'july-wide']) k(`house/${f}.webp`);
  // the big words
  const hero = S.hero && S.hero.length === 2 ? S.hero : tpl.hero, own = S.headline ? half(S.headline) : null; let h1 = '', size = '';
  if (sc === 'flood') {
    const wet = own || hero[0], dry = hero[1], l = (p) => `${esc(p[0])}${p[1] ? ` <em>${esc(p[1])}</em>` : ''}`, ln = Math.max(...[...wet, ...dry].map((t) => t.length)), one = Math.max(wet.join(' ').length, dry.join(' ').length);
    h1 = `<h1 data-f="headline"><span class="wet">${l(wet)}</span><span class="dry" aria-hidden="true">${l(dry)}</span></h1>`; size = `:root{--h1w:${Math.min(13, 92 / one / tpl.per).toFixed(1)}vw;--h1p:${Math.min(27, 92 / ln / tpl.per).toFixed(1)}vw}`;
  } else if (sc === 'house') { const a = own || hero; h1 = `<h1 data-f="headline"><span class="w">${esc(a[0])}${a[1] ? '<br>' + esc(a[1]) : ''}</span><span class="s" aria-hidden="true">${year ? 'And in July,<br>it gets cool.' : ''}</span></h1>`; const n = Math.max(...a.map((t) => t.length)); if (n > 16) size = `h1{font-size:clamp(30px,${(4.6 * 16 / n).toFixed(2)}vw,90px)}@media(max-aspect-ratio:1/1){h1{font-size:${(10.6 * 16 / n).toFixed(2)}vw}}`; }
  if (sc === 'house') size += x.logo ? '.logo-own{max-height:34px}' : it.name.length > 26 ? `.hero header>a:first-child{white-space:nowrap;font-size:min(20px,${(156 / it.name.length).toFixed(2)}vw)}` : '';
  if (sc === 'dash') { const q = S.headline || hero[0]; h1 = `<h1 data-f="headline"><span class="q">${esc(q)}</span><span class="a" aria-hidden="true">${esc(hero[1])}</span></h1>`; if (q.length > 18) size = `.hero h1 .q{font-size:min(${(6 * 18 / q.length).toFixed(2)}vw,13vh)}@media(max-aspect-ratio:1/1){.hero h1 .q{font-size:${(11 * 18 / q.length).toFixed(2)}vw}}`; }
  // what they told us
  const price = (label) => { const p = (S.prices || []).find((y) => y[0].toLowerCase() === label.toLowerCase()); return p ? esc(p[1]) : ''; };
  const every = wk && wk.every((d) => d.open && d.open === wk[0].open && d.close === wk[0].close), late = every && wk[0].close >= '20:00';
  const hours = sc === 'house' && every ? `<p class="open" data-f="hours">Every day, ${row(wk[0])}. Saturday and Sunday too.</p>` : x.hours;
  const lic = S.license ? (/licen[sc]e/i.test(S.license) ? S.license : 'License ' + S.license) : '';
  const adr = `<p data-f="address">${name}<br>${x.map}${lic ? `<br>${esc(lic)}` : open('<br>The license number goes here, if you want it on the page.')}</p>`;
  const qs = [...(S.faq || tpl.faq).filter((q) => !live || !OPEN.test(q[1])), sc === 'dash' ? ['Where are you?', x.where] : ['Where do you work?', x.where], ...(lic ? [['Are you licensed?', `Yes. ${lic}.`]] : live || sc === 'dash' ? [] : [['Are you licensed?', 'The license number goes here, so nobody has to ask.']]), ...(x.hoursLine ? [['When are you open?', x.hoursLine]] : [])];
  const second = x.second, img = (p, more = '') => `<img src="${esc(p.src)}" alt="${esc(p.alt || 'Work by ' + it.name)}" width="${p.w || 1200}" height="${p.h || 800}" loading="lazy" decoding="async"${more}>`;
  const V = {
    name, h1, phone: esc(x.phone), phone10: x.d10, nl: Math.max(12, it.name.length), brand: x.logo ? `<img class="logo-own" src="${esc(x.logo)}" alt="${name}">` : name,
    season: year ? 'year' : 'heat', max: year ? 300 : 100, mo: year ? '3,9' : '9',
    yrp: `${year ? 'Cooling before summer, heating before winter. ' : ''}${price('Yearly check') || open('Your yearly check goes here: what is in it and what it costs.') || 'Call and ask what is in it and what it costs.'}`,
    services: li(x.svc), last: esc(S.last || (late ? `Open until ${clock(wk[0].close)}, every day.` : tpl.last)), hours, adr,
    ways: `<section class="ways" data-f="ways"><h2>${esc(S.ways_head || 'How we do it')}</h2><ol>${li(S.ways || tpl.ways)}</ol></section>`,
    said: x.rv ? `<section class="${tpl.said}"><h2>What people say</h2>${x.rv}</section>` : open(`<section class="${tpl.said}"><h2>What people say</h2><p>Your real Google reviews go here, word for word.</p></section>`),
    faq: qs.map(([q, a]) => `<details><summary>${esc(q)}</summary><p>${esc(a)}</p></details>`).join(''),
    week: wk && wk.every((d) => d.always || d.open) ? `<section class="week"><h2>Pipes don&#39;t wait for Monday. You don&#39;t have to.</h2><ol>${wk.map((d, i) => `<li><b>${['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][i]}</b><span>${row(d)}</span></li>`).join('')}</ol><p>If you can hear water, call. If it can wait, we will say so.</p></section>` : '',
    makes: (S.makes || []).length ? `<section class="makes"><h2>${esc(S.makes_head || 'Cars we see')}</h2><ul>${S.makes.map((m) => `<li>${esc(m)}</li>`).join('')}<li>Yours? Call and ask.</li></ul></section>` : open('<section class="makes"><h2>Cars we see</h2><ul><li>Yours? Call and ask.</li></ul><p>Your list of makes goes here.</p></section>'),
    bay: second ? `<section class="bay" data-f="photo:second">${img(second)}</section>` : live || tpl.scene !== 'dash' ? '' : `<section class="bay" data-f="photo:second"><img src="${k('dash/bay.webp')}" width="1600" height="1000" loading="lazy" alt="An example picture. A photo of your own shop goes here."></section>`,
    gallery: x.gal,
  };
  const fill = (t) => t.replace(/\[\[k:([^\]]+)\]\]/g, (_, f) => k(f)).replace(/\[\[open:([^\]]*)\]\]/g, (_, t2) => open(t2)).replace(/\[\[price:([^\]]*)\]\]/g, (_, l) => (price(l) ? `<b>${price(l)}</b>` : open('<b>Your price goes here</b>'))).replace(/\[\[(\w+)\]\]/g, (m, n) => (n in V ? V[n] : m));
  return { css: fill(tpl.style) + size + MORE, head: fill(tpl.head), body: `<div class="fold" id="top">${x.note}${x.says}${fill(tpl.hero_html)}</div>\n<main>${fill(tpl.bodies[0])}</main>${x.foot}${x.d10 ? `<a class="thumb ring call" href="tel:+1${x.d10}" data-f="phone">Call ${esc(x.phone)}</a>` : ''}` };
}
const MORE = `
.logo-own{display:block;max-height:46px;max-width:44vw;width:auto}.tellnow{max-width:none;margin:0;position:relative;z-index:9;background:#fff;color:#111;font:700 16px/1.35 var(--t);text-align:center;padding:11px 16px}
.quote{margin:0 0 24px;font-size:20px;line-height:1.45;max-width:60ch}.quote footer{font-size:15px;margin-top:8px}.fgal{background:var(--bg);color:var(--ink);padding:clamp(56px,8vw,120px) var(--pad,20px)}.fgal .w{max-width:1400px;margin:auto}.fgal h2{margin-bottom:28px}.gal{display:grid;gap:14px}.gal img{width:100%;height:auto;aspect-ratio:3/2;object-fit:cover}@media(min-width:900px){.gal:not(.n1){grid-template-columns:1fr 1fr}}
.foot{background:var(--bg);color:var(--ink);padding:36px var(--pad,20px) 110px;font-size:16px}.foot .w{display:grid;gap:10px}.foot b{font:700 20px/1.3 var(--t);color:inherit}.foot nav{display:flex;flex-wrap:wrap;gap:0 20px}.foot a,[data-f=address] a{display:inline-flex;align-items:center;min-height:44px;color:inherit}`;

/** the pages behind the first one: same colours and letters, no scene */
export const FLAG_SUB = `*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}body{margin:0;background:var(--bg);color:var(--ink);font:400 18px/1.55 var(--t);overflow-x:clip}h1,h2,h3,p,ul,ol{margin:0;padding:0}h1,h2,h3{font-family:var(--d);line-height:1.06;letter-spacing:-.02em;text-wrap:balance}a{color:inherit}img{display:block}
.w{width:min(1240px,100% - 40px);margin-inline:auto}.call{display:inline-flex;align-items:center;justify-content:center;min-height:52px;padding:0 26px;border-radius:var(--r,10px);background:var(--hot);color:var(--on);font:700 18px/1.2 var(--t);text-decoration:none;cursor:pointer}.note{background:var(--ink);color:#fff;font:600 13px/1.3 var(--t);padding:8px 10px;text-align:center}.slot{border:2px dashed currentColor;border-radius:10px;padding:14px 16px}.fine{font-size:15px}
.hours{width:100%;max-width:520px;border-collapse:collapse}.hours td{padding:9px 0;border-bottom:1px solid color-mix(in srgb,var(--ink) 24%,transparent)}.hours td+td{text-align:right}:focus-visible{outline:3px solid var(--ink);outline-offset:3px}
.bar{position:fixed;z-index:8;left:0;right:0;bottom:0;padding:10px 16px max(10px,env(safe-area-inset-bottom));background:var(--bg);border-top:1px solid color-mix(in srgb,var(--ink) 18%,transparent)}.bar .call{width:100%}@media(max-width:899px){body{padding-bottom:82px}}@media(min-width:900px){.bar{display:none}}`;
