// The sections of a made website. part(id, ctx) -> { id, label, html, g } or null (nothing to show: no pictures, switched off).
//   ctx = { C: the words (pack + his changes), s: spec, D: dress, pics: [{ n, alt, at }], take(n) -> the next pictures, g: ground }      Everything that comes from him or a pack goes through esc().
// Never on a page: an invented review, licence, year, person, phone number or address. Those are blanks (B) he fills by saying them; prices and hours say that they are examples.
import { icon } from './icons.js';
export const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
/** a text in its sentences */
export const lines = (t) => (String(t).replace(/\b(St|Mt|Ft|Dr|Mr|Ms|Mrs|No|vs|approx)\. /g, '$1.\u0001').match(/[^.?]+(?:[.?](?! [A-Z])[^.?]*)*[.?]?/g) || ['']).map((x) => x.replace(/\u0001/g, ' ').trim()).filter(Boolean);
const B = (k, words) => `<span class="b" data-b="${k}" role="button" tabindex="0">${esc(words)}</span>`, FACT = { phone: 'Your phone number', address: 'Your address', email: 'Your email', hours: 'Your opening hours' };
export const fact = (c, k) => (c.s.facts && c.s.facts[k] ? esc(c.s.facts[k]) : B(k, FACT[k] || k));
export const img = (p, lazy = true) => (p ? `<img src="pic:${esc(p.n)}" alt="${esc(p.alt)}"${p.at ? ` style="--at:${esc(p.at)}"` : ''}${lazy ? ' loading="lazy"' : ''}>` : '');
const quote = (c, two) => `<button type="button" class="go${two ? ' two' : ''}" data-to="contact">${esc(c.C.go)}</button>`, call = (c, cls = 'go two') => (c.s.facts && c.s.facts.phone ? `<a class="${cls}" href="tel:${esc(c.s.facts.phone.replace(/[^+\d]/g, ''))}" data-call>${esc(c.C.call || 'Call')}</a>` : `<button type="button" class="${cls}" data-call>${esc(c.C.call || 'Call')}</button>`);
const head = (h, p) => `<div class="zh"><h2>${esc(h)}</h2>${p ? `<p>${esc(p)}</p>` : ''}</div>`, price = (x) => (x.from ? `<span class="zpr"><small>from</small> $${esc(String(x.from).replace(/^\$/, ''))}${x.per ? ` <small>${esc(x.per)}</small>` : ''}</span>` : ''), W = (h) => `<div class="w">${h}</div>`, H3 = (t) => `<h3>${esc(t)}</h3>`, P = (t) => (t ? `<p>${esc(t)}</p>` : ''), EX = 'Prices are examples until the business sets its own.', li = (L, f) => L.map(f).join('');

/* ---- first screens: the shared ones. The 22 drawn ones come from ../../site60/looks-*.js (build.js) */
export function hero(c) {
  const { C, D } = c, p = c.take(1)[0], kind = p ? D.hero : 'type', acts = `<div class="acts${c.s.big ? ' zbig' : ''}">${quote(c)}${call(c)}</div>`, h = `<h1>${esc(C.h)}</h1>`, sub = `<p class="sub">${esc(C.sub)}</p>`, ph = p ? `<div class="ph">${img(p, false)}</div>` : '';
  if (kind === 'full') return `<header class="zhero h-full">${ph}<div class="w">${h}${sub}${acts}</div></header>`;
  if (kind === 'stack') return `<header class="zhero h-stack"><div class="w">${h}<div class="low">${sub}${acts}</div></div>${ph}</header>`;
  if (kind === 'press') return `<header class="zhero h-press"><div class="w">${h}${sub}${acts}</div>${ph}</header>`;
  if (kind === 'card') return `<header class="zhero h-card">${ph}<div class="txt">${h}${sub}${acts}</div></header>`;
  if (kind === 'type') return `<header class="zhero h-type"><div class="w">${icon(C.svc.list[0] && C.svc.list[0].i || 'spark')}${h}${sub}${acts}</div></header>`;
  return `<header class="zhero h-split"><div class="w in"><div>${h}${sub}${acts}</div>${ph}</div></header>`;
}
export const strip = (c, g) => (c.C.strip && c.C.strip.length ? `<div class="zs g-${g}"><div class="w"><ul>${li(c.C.strip.slice(0, 4), (t) => `<li>${icon('check')}<span>${esc(t)}</span></li>`)}</ul></div></div>` : '');

/* ---- what every page has */
const V = {
  about: (c) => { const A = c.C.about, p = c.take(1)[0], v = c.D.cut.about === 'wide' ? 'wide' : 'side'; return { v: `v-${v}`, h: W(v === 'wide' ? `<div class="zab"><h2>${esc(A.h)}</h2><div class="tx">${li(A.p, P)}</div>${p ? `<div class="ph">${img(p)}</div>` : ''}</div>` : `<div class="zab"><div><h2>${esc(A.h)}</h2><div class="tx">${li(A.p, P)}</div></div>${p ? `<div class="ph">${img(p)}</div>` : ''}</div>`) }; },
  svc: (c) => {
    const S = c.C.svc, L = S.list, ex = L.some((x) => x.from) && !c.s.priced ? `<p class="zx">${EX}</p>` : ''; let k = c.s.cut && c.s.cut.svc || c.D.cut.svc; const p = k === 'photo' ? c.take(2) : k === 'acc' ? c.take(1) : []; if (k === 'photo' && p.length < 2 || k === 'acc' && !p.length) k = 'rows';
    const card = (x) => `<li>${icon(x.i)}${H3(x.n)}${P(x.t)}${price(x)}</li>`, row = (x) => `<li>${H3(x.n)}${P(x.t)}${price(x) || '<span></span>'}</li>`;
    if (k === 'tiles') return { h: `${W(head(S.h, S.p))}<ul class="ztiles">${li(L, (x) => `<li>${icon(x.i)}${H3(x.n)}${P(x.t)}${price(x)}</li>`)}</ul>${ex ? W(ex) : ''}` };
    if (k === 'cards') return { h: W(`${head(S.h, S.p)}<ul class="zcards">${li(L, card)}</ul>${ex}`) };
    if (k === 'photo') return { h: W(`${head(S.h, S.p)}<div class="zph">${li(L.slice(0, 2), (x, i) => `<figure><div class="ph">${img(p[i])}</div><div class="tx">${H3(x.n)}${P(x.t)}${price(x)}</div></figure>`)}${L.length > 2 ? `<div class="s4">${li(L.slice(2), (x) => `<div class="tx" style="display:grid;gap:8px;align-content:start">${H3(x.n)}${P(x.t)}${price(x)}</div>`)}</div>` : ''}</div>${ex}`) };
    if (k === 'acc') return { h: W(`<div class="zacc"><div>${head(S.h, S.p)}${li(L, (x, i) => `<details class="zd"${i ? '' : ' open'}><summary>${H3(x.n)}${icon('down')}</summary><div class="in">${P(x.t)}${price(x)}</div></details>`)}${ex}</div><div class="ph">${img(p[0])}</div></div>`) };
    return { h: W(`${head(S.h, S.p)}<ul class="zrows">${li(L, row)}</ul>${ex}`) };
  },
  steps: (c) => ({ v: `v-${c.D.cut.steps}`, h: W(`${head(c.C.steps.h, c.C.steps.p)}<ol class="zst">${li(c.C.steps.list, ([t, x]) => `<li>${H3(t)}${P(x)}</li>`)}</ol>`) }),
  why: (c) => { const L = `<ul class="zwy">${li(c.C.why.list, ([t, x]) => `<li>${H3(t)}${P(x)}</li>`)}</ul>`, v = c.D.cut.why; return { v: `v-${v}`, h: W(v === 'side' ? `<div class="zsd">${head(c.C.why.h, c.C.why.p)}${L}</div>` : head(c.C.why.h, c.C.why.p) + L) }; },
  gal: (c) => {
    const reel = c.D.cut.gal === 'reel', p = c.take(c.s.morepics ? 9 : 6, true); if (p.length < 3) return null; const L = li(p, (x) => `<li><button type="button" data-big="pic:${esc(x.n)}" data-alt="${esc(x.alt)}">${img(x)}<span>${esc(x.alt)}</span></button></li>`);
    return { h: `${W(head(c.C.gal.h, c.s.pics && c.s.pics.length ? '' : 'Example pictures. Your own work goes here.'))}${reel ? `<ul class="zre">${L}</ul>` : W(`<ul class="zga n${p.length}">${L}</ul>`)}` };
  },
  calc: (c) => {
    const K = c.C.calc; if (!K || !K.fields) return null; const f = (x, i) => (x.k === 'per' ? `<div><label class="q" for="cq${i}"><span>${esc(x.q)}</span><output id="co${i}"></output></label><input type="range" id="cq${i}" data-i="${i}" min="${+x.min}" max="${+x.max}" step="${+x.step}" value="${+x.start}"></div>`
      : `<fieldset><legend class="q">${esc(x.q)}</legend><div class="zch">${li(x.opts, (o, j) => `<label><input type="${x.k === 'plus' ? 'checkbox' : 'radio'}" name="cq${i}" value="${j}" data-i="${i}"${x.k !== 'plus' && !j ? ' checked' : ''}><span>${esc(o[0])}</span></label>`)}</div></fieldset>`);
    return { h: W(`${head(K.h, K.p)}<div class="zca" data-calc="${esc(JSON.stringify({ base: +K.base || 0, per: K.per || '', fields: K.fields.map((x) => ({ k: x.k, unit: x.unit || '', rate: +x.rate || 0, opts: (x.opts || []).map((o) => +o[1]) })) }))}"><form>${K.fields.map(f).join('')}</form><div class="zto" aria-live="polite"><p>${c.s.priced ? 'That comes to about' : 'With example prices, about'}</p><b id="ctot"></b><p>${esc(K.note || '')}</p><button type="button" class="go" data-to="contact" data-calcgo>${esc(K.go || 'Send us these numbers')}</button></div></div>`) };
  },
  prices: (c) => ({ h: W(`${head(c.s.words && c.s.words['prices.h'] || 'What it costs', 'Plain numbers before anybody comes out. The final price depends on the job, and you get it first.')}<ul class="zrows">${li(c.C.svc.list, (x) => `<li>${H3(x.n)}${P(lines(x.t || '')[0])}${price(x) || `<span class="zpr">${B('price', 'Your price')}</span>`}</li>`)}</ul>${c.s.priced ? '' : `<p class="zx">${EX}</p>`}`) }),
  area: (c) => { const A = c.C.area, hoods = (c.s.hoods && c.s.hoods.length ? c.s.hoods : c.hoods) || [], t = c.s.town; return { h: W(`<div class="zar">${head(A.h)}${hoods.length ? `<ul>${li(hoods, (x) => `<li>${esc(x)}</li>`)}</ul>` : ''}<div class="x"><p>${esc(A.p)}</p>${t ? `<a class="go two" data-map href="https://www.google.com/maps/search/?api=1&amp;query=${encodeURIComponent(c.s.facts && c.s.facts.address || t)}">${icon('map')}Open the map</a>` : ''}</div></div>`) }; },
  faq: (c) => ({ h: W(`<div class="zqa">${head(c.C.faqh || 'Questions people ask')}<div>${li(c.C.faq, ([q, a], i) => `<details class="zd"${i ? '' : ' open'}><summary><span>${esc(q)}</span>${icon('down')}</summary><div class="in">${P(a)}</div></details>`)}</div></div>`) }),
  contact: (c) => {
    const F = c.C.form, hours = c.s.facts && c.s.facts.hours ? null : c.C.hours || [];
    return { h: W(`<div class="zfo"><div>${head(F.h, F.p)}<form id="rq" autocomplete="off"><fieldset><legend>${esc(F.q || 'What is it about?')}</legend><div class="zch">${li(F.what, (o, i) => `<label><input type="radio" name="what" value="${esc(o)}"${i ? '' : ' checked'}><span>${esc(o)}</span></label>`)}</div></fieldset><fieldset><legend>Which day suits you?</legend><div class="zch" id="days"></div></fieldset><label><legend>${esc(F.ask)}</legend><textarea name="text" rows="3"></textarea></label><fieldset><legend>How do we reach you?</legend><div class="tw"><input type="text" name="who" placeholder="Your name" aria-label="Your name"><input type="tel" name="num" placeholder="Your phone" aria-label="Your phone"></div></fieldset><div><button class="go">${esc(F.go || 'Send it')}</button></div></form><div id="got" class="got" tabindex="-1" hidden>The business gets this on its phone:<b id="gotb"></b>This is a draft, so nothing was sent.<br><button type="button" id="again">Write another one</button></div></div>
<div><dl><dt>Phone</dt><dd>${c.s.facts && c.s.facts.phone ? call(c, '') : fact(c, 'phone')}</dd><dt>Address</dt><dd>${fact(c, 'address')}</dd>${c.s.facts && c.s.facts.email ? `<dt>Email</dt><dd>${fact(c, 'email')}</dd>` : ''}${hours && !hours.length ? '' : `<dt>Hours</dt><dd>${hours ? `<span class="op" id="open" hidden></span><div class="hr" data-hours="${esc(JSON.stringify(hours))}">${li(hours, ([d, h]) => `<span data-d="${esc(d)}">${esc(d)}</span><span>${esc(h)}</span>`)}</div><p class="zx" style="margin-top:12px">Example hours.</p>` : fact(c, 'hours')}</dd>`}</dl></div></div>`) };
  },
  /* only when he asks */
  reviews: (c) => ({ h: W(`${head('What people say', 'Three places for real words from real customers. Ask the last three people you worked for.')}<ul class="zrv">${li([1, 2, 3], () => `<li><p class="zm">A customer writes two sentences about the work, in their own words.</p><span>${B('review', 'First name, part of town')}</span></li>`)}</ul>`) }),
  team: (c) => ({ h: W(`${head('Who you will meet', 'Faces make a phone call easier. A phone photo by a window is enough.')}<div class="zte">${li(c.C.team || ['The one who answers the phone', 'The one who comes out', 'The one who writes the offer'], (t) => `<div><div class="ph">${icon('camera')}</div>${H3(t)}<p>${B('name', 'Name')}</p></div>`)}</div>`) }),
  offer: (c) => { const O = c.C.offer || ['A reason to call this week', 'Put one small, real offer here and take it down when it is over.']; return { h: W(`<div class="zba"><h2>${esc(O[0])}</h2><p>${esc(O[1])}</p><div class="acts" style="margin-top:30px">${quote(c)}</div></div>`) }; },
  news: (c) => ({ h: W(`<div class="zba"><h2>One short mail a month</h2><p>A useful tip for the season, and the first look at free dates. No mail in between.</p><form id="nl" class="acts" style="margin-top:30px"><input type="text" inputmode="email" aria-label="Your email" placeholder="Your email" style="min-height:54px;padding:12px 18px;border:1.5px solid var(--l);border-radius:min(var(--r),14px);background:transparent;flex:1 1 260px;max-width:420px"><button class="go">Put me on the list</button></form></div>`) }),
  video: () => ({ h: W(`${head('See it once', 'Thirty seconds on a phone are enough: the work, the place, the faces.')}<div style="aspect-ratio:16/9;border:2px dashed var(--l);border-radius:min(var(--r),24px);display:grid;place-items:center"><span>${B('video', 'Your video goes here')}</span></div>`) }),
  note: (c, x) => ({ h: W(`<div class="zba"><h2>${esc(x.h)}</h2>${P(x.p)}</div>`) }),
};
/* ---- what he did not ask for: one renderer per type of README.md */
const M = {
  first: (c, x) => `${head(x.h, x.p)}<ol class="zfi">${li(x.list, ([t, p]) => `<li>${H3(t)}${P(p)}</li>`)}</ol><div class="acts" style="margin-top:34px">${call(c, 'go')}</div>`,
  checks: (c, x) => `${head(x.h, x.p)}<ul class="zck">${li(x.list, ([t, p]) => `<li><label><input type="checkbox"><b>${esc(t)}</b><span>${esc(p)}</span></label></li>`)}</ul><div class="end"><p><span class="n"></span>${esc(x.end || '')}</p>${quote(c)}</div>`,
  season: (c, x) => `${head(x.h, x.p)}<ul class="zse">${li(x.list, ([t, p]) => `<li data-s="${esc(t.toLowerCase())}">${H3(t)}${P(p)}</li>`)}</ul>`,
  compare: (c, x) => `${head(x.h, x.p)}<div class="zco" tabindex="0" role="region" aria-label="${esc(x.h)}"><table><thead><tr><th></th>${li(x.cols, (h) => `<th scope="col">${esc(h)}</th>`)}</tr></thead><tbody>${li(x.rows, (r) => `<tr><th scope="row">${esc(r[0])}</th>${li(r.slice(1), (v, i) => `<td data-h="${esc(x.cols[i] || '')}">${esc(v)}</td>`)}</tr>`)}</tbody></table></div>`,
  pick: (c, x) => `${head(x.h, x.p)}<div class="zpi"><div class="o">${li(x.list, ([q, a, w], i) => `<button type="button" aria-pressed="${!i}" data-a="${esc(a)}" data-w="${esc(w)}">${esc(q)}</button>`)}</div><div class="a" aria-live="polite">${H3(x.list[0][1])}${P(x.list[0][2])}<div class="acts">${quote(c)}</div></div></div>`,
  board: (c, x) => `${head(x.h, x.p)}<div class="zbo">${li(x.groups, ([g, L]) => `<div>${H3(g)}<ul>${li(L, ([n, d, p]) => `<li><b>${esc(n)}</b><i></i><em>${p === '' || p == null ? '' : '$' + esc(String(p).replace(/^\$/, ''))}</em>${d ? `<span>${esc(d)}</span>` : ''}</li>`)}</ul></div>`)}</div>${c.s.priced ? '' : `<p class="zx">${EX}</p>`}`,
  plan: (c, x) => `${head(x.h, x.p)}<ul class="zpl">${li(x.rows, ([d, L]) => `<li data-d="${esc(d)}">${H3(d)}<div>${li(L, ([t, n]) => `<span><b>${esc(t)}</b>${esc(n)}</span>`)}</div></li>`)}</ul>${x.real ? '' : '<p class="zx">Example week.</p>'}`,
  care: (c, x) => `${head(x.h, x.p)}<ul class="zcr">${li(x.list, ([t, p]) => `<li>${H3(t)}${P(p)}</li>`)}</ul>`,
  band: (c, x) => `<div class="zba"><h2>${esc(x.h)}</h2>${P(x.p)}</div>`,
};
export const LABEL = { about: 'About', svc: 'Services', steps: 'How it works', why: 'Why us', gal: 'Pictures', calc: 'Price calculator', prices: 'Prices', area: 'Where we come', faq: 'Questions', contact: 'Contact', reviews: 'Reviews', team: 'Team', offer: 'Offer', news: 'Newsletter', video: 'Video' };
export const KNOWN = Object.keys(V).filter((k) => k !== 'note');
/** the grounds a section likes, in order; the page never puts two strong ones side by side (build.js) */
export const GROUND = { about: 'paper', svc: 'tint', steps: 'paper', why: 'deep', gal: 'paper', calc: 'tint', prices: 'tint', area: 'deep', faq: 'paper', contact: 'tint', reviews: 'paper', team: 'paper', offer: 'ac', news: 'deep', video: 'paper', note: 'ac', first: 'deep', checks: 'paper', season: 'paper', compare: 'paper', pick: 'tint', board: 'paper', plan: 'deep', care: 'paper', band: 'ac' };
export function part(id, c) {
  const x = (c.C.more || []).find((m) => m.id === id) || (c.s.notes || []).find((m) => m.id === id); let r = null, t = id, label = LABEL[id];
  if (x && M[x.type]) { t = x.type; r = { h: W(M[x.type](c, x)) }; label = x.label; } else if (x) { t = 'note'; r = V.note(c, x); label = x.label || x.h; } else if (V[id]) { r = V[id](c); label = c.C.labels && c.C.labels[id] || label; }
  return r ? { id, label, t, v: r.v || '', h: r.h } : null;
}
export function nav(c, parts) { const pick = parts.filter((p) => !/^(?:about|contact|why|gal)$/.test(p.id)).slice(0, 4), all = parts; return `<nav class="znav${c.nameHero ? ' atop' : ''}" aria-label="Main"><div class="w"><button type="button" class="zname" data-to="top">${esc(c.s.name)}</button><ul>${li(pick, (p) => `<li><button type="button" data-to="${esc(p.id)}">${esc(p.label)}</button></li>`)}</ul>${quote(c)}<button type="button" class="zmb" aria-expanded="false" aria-controls="sheet">Menu<i></i></button></div></nav><div class="zsheet" id="sheet" hidden>${li(all, (p) => `<button type="button" class="l" data-to="${esc(p.id)}">${esc(p.label)}</button>`)}<p>${fact(c, 'phone')}</p></div>`; }
export function foot(c, parts) { return `<footer class="zen"><div class="w"><p class="n">${esc(c.s.name)}</p><div class="g">${li(parts, (p) => `<button type="button" data-to="${esc(p.id)}">${esc(p.label)}</button>`)}</div><small>${c.s.town ? `${esc(c.C.say1)} in ${esc(c.s.town)}. ` : ''}This page is a draft. Prices, hours and pictures are examples until the business puts in its own.${c.cred ? ` ${esc(c.cred)}` : ''}</small></div></footer><div class="dock">${call(c)}${quote(c)}</div>`; }
