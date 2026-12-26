/* ADS SERVICE · one landing page per ad, as ONE self-contained HTML file (no outside font, script or picture; about 12 KB). The headline is the
   ad's own headline, so the person who clicked sees what they clicked. One action: call. The form opens the visitor's own mail app unless the
   client has a form address. Nothing is claimed that the client did not tick. */
import {esc, clean, slug} from './adscore.js?v=1';
import {trade, services} from './trades.js?v=1';
import {searchAds, factLines} from './copy.js?v=1';
import {mark, onHot} from './art.js?v=1';

const mix = (a, b, k) => '#' + [1, 3, 5].map(i => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - k) + parseInt(b.slice(i, i + 2), 16) * k).toString(16).padStart(2, '0')).join('');
export function landing(raw, sid) {
  const i = clean(raw), t = trade(i.trade), ads = searchAds(i), ad = ads.find(a => a.id === sid) || ads[0], s = services(i).find(v => v.id === ad.id), p = t.pal, f = factLines(i), biz = i.business || 'Your business', town = i.town || 'your town';
  const tel = i.phone.replace(/[^\d+]/g, ''), dark = onHot(p.bg) === '#FFFFFF', deep = dark ? p.bg : p.ink, low = v => v === v.toUpperCase() ? v : v.replace(/\b([A-Z])([a-z])/g, (m, a, b) => a.toLowerCase() + b).replace(/\bhvac\b/gi, 'HVAC').replace(/\bac\b/gi, 'AC').replace(/\bev\b/gi, 'EV');
  const call = tel ? `<a class="b" href="tel:${esc(tel)}">Call ${esc(i.phone)}</a>` : `<a class="b" href="#write">Send a message</a>`;
  const others = services(i).filter(v => v.id !== s.id && i.services.includes(v.id)), ld = {'@context': 'https://schema.org', '@type': 'LocalBusiness', name: biz, ...(i.phone ? {telephone: i.phone} : {}), ...(i.site ? {url: i.site} : {}), areaServed: town, makesOffer: {'@type': 'Offer', itemOffered: {'@type': 'Service', name: s.n}}};
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>${esc(s.n)} in ${esc(town)} | ${esc(biz)}</title>
<meta name="description" content="${esc(s.does)} ${esc(biz)}, ${esc(town)}.">
<meta name="robots" content="noindex"><!-- an ad page: it must not compete with the main site in search -->
<meta name="theme-color" content="${p.bg}">
<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, '\\u003c')}</script>
<style>
:root{--bg:${p.bg};--ink:${p.ink};--hot:${p.hot};--on:${onHot(p.hot)};--soft:${p.soft};--paper:#fff;--text:#141b26;--quiet:#51606f;--line:#d8dfe6;--f:system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color-scheme:light}
@media(prefers-color-scheme:dark){:root{--paper:${mix(deep, '#07090d', .72)};--text:#f0f3f7;--quiet:#a9b5c2;--line:#33404d;color-scheme:dark}}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--text);font:400 1.0625rem/1.55 var(--f);-webkit-text-size-adjust:100%}
.w{max-width:1080px;margin:0 auto;padding:0 24px}h1,h2,h3{margin:0;line-height:1.05;letter-spacing:-.03em;text-wrap:balance}p{margin:0}a{color:inherit}
header{background:var(--bg);color:var(--ink);overflow:hidden}.top{display:flex;justify-content:space-between;align-items:center;gap:16px;min-height:72px;font-weight:650}.top a{display:inline-flex;align-items:center;min-height:44px;white-space:nowrap}
.h{display:grid;gap:32px;padding:32px 0 56px;position:relative}.h h1{font-size:clamp(2.75rem,1.7rem + 5vw,5rem);font-weight:750}.h .s{font-size:1.25rem;line-height:1.45;margin:20px 0 28px;max-width:34ch}
.art{width:min(62vw,280px);height:auto;justify-self:end;margin:0 -12px -8px 0}.b{display:inline-flex;align-items:center;justify-content:center;min-height:56px;padding:0 28px;border-radius:12px;border:0;background:var(--hot);color:var(--on);font:700 1.125rem/1.2 var(--f);text-decoration:none;cursor:pointer}
.b:focus-visible,a:focus-visible,input:focus-visible,textarea:focus-visible,summary:focus-visible{outline:3px solid currentColor;outline-offset:3px}.alt{display:block;margin-top:12px;min-height:44px;line-height:44px;font-weight:600}
.facts{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:0 32px;border-bottom:1px solid var(--line)}.facts li{padding:18px 0;font-weight:650}
section{padding:56px 0}h2{font-size:clamp(1.75rem,1.3rem + 1.8vw,2.5rem);font-weight:720}ol{list-style:none;counter-reset:n;margin:32px 0 0;padding:0;display:grid;gap:24px}ol li{counter-increment:n;border-top:2px solid var(--text);padding-top:16px}ol li::before{content:counter(n);display:block;font-size:2.5rem;line-height:1;font-weight:750;margin-bottom:12px}
ol b{display:block;font-size:1.1875rem}.q{color:var(--quiet)}.two{display:grid;gap:40px;border-top:1px solid var(--line)}.svc{list-style:none;margin:24px 0 0;padding:0}.svc li{padding:16px 0;border-top:1px solid var(--line)}.svc b{display:block}
form{display:grid;gap:16px;margin-top:24px}label{display:grid;gap:6px;font-weight:600}input,textarea{width:100%;min-height:52px;padding:14px;border:1.5px solid var(--quiet);border-radius:10px;background:transparent;color:inherit;font:400 1.0625rem/1.4 var(--f)}textarea{min-height:120px}
.tel{white-space:nowrap}footer{border-top:1px solid var(--line);padding:32px 0 calc(112px + env(safe-area-inset-bottom));color:var(--quiet);font-size:.9375rem}.bar{position:fixed;left:0;right:0;bottom:0;padding:12px 16px calc(12px + env(safe-area-inset-bottom));background:var(--paper);border-top:1px solid var(--line)}.bar .b{width:100%}
.smp{background:#0a0e14;color:#fff;text-align:center;font-weight:600;font-size:.9375rem;padding:8px 16px}
@media(min-width:820px){.h{grid-template-columns:1.35fr 1fr;align-items:center;padding:40px 0 72px}.art{width:100%;max-width:420px;margin:0}ol{grid-template-columns:repeat(3,1fr)}.two{grid-template-columns:1fr 1fr;gap:72px}.bar{display:none}footer{padding-bottom:48px}section{padding:80px 0}}
</style>
</head>
<body>
${i.sample ? `<p class="smp">Sample page for ${esc(biz)}, not a real business</p>\n` : i.draft ? `<p class="smp">A draft made for ${esc(biz)}, not published</p>\n` : ''}<header><div class="w">
<div class="top"><span>${esc(biz)}</span>${tel ? `<a href="tel:${esc(tel)}">${esc(i.phone)}</a>` : ''}</div>
<div class="h"><div><h1>${esc(ad.pin)}</h1><p class="s">${esc(s.say)}? ${esc(s.does)}</p>${call}${tel ? '<a class="alt" href="#write">or send a message</a>' : ''}</div>
<svg class="art" viewBox="0 0 400 400" aria-hidden="true">${mark(t.id, p.hot, p.ink, p.soft)}</svg></div>
</div></header>
<main><div class="w">
${f.length || i.offer ? `<ul class="facts">${[i.offer, ...f.map(x => x.s.replace(/\.$/, ''))].filter(Boolean).map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}
<section><h2>What happens when you call</h2><ol>
<li><b>Say what you need</b><span class="q">Two minutes is enough. A photo helps if you have one.</span></li>
<li><b>Agree a time</b><span class="q">${esc(biz)} tells you when there is an opening.</span></li>
<li><b>${i.facts.price ? 'Hear the price first' : 'Ask about the price'}</b><span class="q">${i.facts.price ? 'You hear it before the work starts.' : 'Ask what it costs before you say yes.'}</span></li></ol></section>
<section class="two"><div><h2 id="write">Send a message</h2>
<form action="mailto:${esc(i.email || 'you@example.com')}" method="post" enctype="text/plain"><label>Your name<input name="Name" autocomplete="name" required></label><label>Phone or email<input name="Reach me at" autocomplete="tel" required></label><label>What do you need?<textarea name="Need" required>${esc(s.n)}: </textarea></label><button class="b">Write the message</button><p class="q">This opens your mail app. Your details go only to ${esc(biz)}.</p></form></div>
${others.length ? `<div><h2>Also in ${esc(town)}</h2><ul class="svc">${others.map(o => `<li><b>${esc(o.n)}</b><span class="q">${esc(o.does)}</span></li>`).join('')}</ul></div>` : ''}</section>
</div></main>
<footer><div class="w"><p>${esc(biz)}, ${esc(town)}${i.state ? ', ' + esc(i.state) : ''}${i.phone ? '. <span class="tel">' + esc(i.phone) + '</span>' : ''}</p><p>This page sets no cookies and does not track you.</p></div></footer>
<div class="bar">${call}</div>
</body>
</html>
`.replace(/\n\n+/g, '\n');
}
export const landingName = (i, sid) => slug(services(clean(i)).find(s => s.id === sid)?.n || sid) + '.html';
