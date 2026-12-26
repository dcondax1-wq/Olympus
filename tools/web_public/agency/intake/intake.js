// The intake form. State = one flat object `f`; toIntake(f) (intakecore.js) is the only thing that leaves this page. Photos stay in memory and go
// out through the person's own share sheet; nothing is uploaded. Links: ?code=FR-12 ?package=callengine ?pay=no_upfront ?to=address
import * as C from './intakecore.js?v=1';
import { $, $$, esc, getJSON, brand, themeButton, toast, copy, download, sitePhone } from '../portal/kit.js?v=1';
import { usd, decodeIntake } from '../portal/clientcore.js?v=1';

const KEY = 'agency.intake.v2', q = new URLSearchParams(location.search);
let B = null, ME = { name: '', phone: '', email: '' }, at = 0, tried = false, logo = null, photos = [];   // logo/photos: {name, blob, url}
const blankDays = () => C.DAYS.map((_, i) => (i < 5 ? { closed: false, open: '09:00', close: '17:00' } : { closed: true, open: '09:00', close: '13:00' }));
let f = { services: [], days: blankDays(), always: false, hoursTouched: false, package: 'starter', style: 'clean', goals: '' };
try { const o = JSON.parse(localStorage.getItem(KEY) || 'null'); if (o && o.f && typeof o.f === 'object') { f = { ...f, ...o.f }; at = Math.max(0, Math.min(9, +o.at || 0)); if (!Array.isArray(f.days) || f.days.length !== 7) f.days = blankDays(); if (!Array.isArray(f.services)) f.services = []; } } catch { /* a fresh start */ }
if (q.get('code')) f.code = q.get('code');
if (['starter', 'callengine', 'signature3d'].includes(q.get('package'))) f.package = q.get('package');
if (q.get('pay') === 'no_upfront') { f.package = 'starter'; f.pay = 'no_upfront'; }
const save = () => { try { localStorage.setItem(KEY, JSON.stringify({ f, at, t: Date.now() })); } catch { /* private mode: fine */ } };
export function intake() {
  return C.toIntake({ ...f, trade: f.trade === 'other' ? f.trade_other : f.trade, hours: f.hoursTouched ? C.hoursString(f.days, f.always) : '', logo: '', photos: [], logo_file: logo && logo.name, photo_files: photos.map((p) => p.name) });
}
function prefill(k) {
  for (const x of ['name', 'phone', 'email', 'address', 'town', 'state', 'zip', 'domain', 'tagline', 'about', 'goals', 'proof', 'like', 'code', 'contact', ...C.LINKS]) if (!f[x] && k[x]) f[x] = k[x];
  if (!f.areas && k.areas.length) f.areas = k.areas.join(', ');
  if (!f.trade && k.trade) { if (C.TRADES.some((t) => t[0] === k.trade)) f.trade = k.trade; else { f.trade = 'other'; f.trade_other = k.trade; } }
  if (!f.services.length) f.services = k.services.map((x) => [...x]);
  const h = !f.hoursTouched && C.parseHours(k.hours); if (h) { f.always = k.hours === '24/7'; if (!f.always) f.days = h.map((d, i) => ({ ...blankDays()[i], ...(d.closed ? { closed: true } : d.open ? d : { closed: true }) })); f.hoursTouched = true; }
  if (k.needdomain && !f.domain) f.needdomain = true; if (k.style) f.style = k.style; f.package = k.package; if (k.pay === 'none') f.pay = 'no_upfront'; save();
}
const ids = () => B.packages.map((p) => p.id);
const errs = () => C.check(intake(), ids());

// ---- the screens: [short name, heading, fields it owns, html]
const inp = (id, label, o = {}) => `<div class="f"><label for="${id}">${label}${o.hint ? `<span class="hint">${o.hint}</span>` : ''}</label>${o.area ? `<textarea id="${id}" maxlength="${C.LIMITS[id] || 400}" data-f="${id}">${esc(f[id])}</textarea>`
  : `<input id="${id}" data-f="${id}" value="${esc(f[id])}" type="${o.type || 'text'}" maxlength="${id === 'areas' ? 400 : C.LIMITS[id] || 200}" ${o.attr || ''}>`}<p class="err" id="e-${id}" hidden></p></div>`;
const S = [
  { n: 'Start', h: 'Let\u2019s put your business online', own: [], html: () => `<p class="lead">About 10 minutes. You type, and your site takes shape while you go. Skip what you don\u2019t know.</p><div class="row" style="margin-top:24px"><button type="submit" class="btn main">${f.name ? 'Carry on' : 'Start'}</button></div><p class="small soft" style="margin-top:16px">Your answers stay on this phone until you send them.</p><div class="stage peekin">${phone(2)}</div>` },
  { n: 'Business', h: 'What is your business?', own: ['name', 'trade'], html: () => inp('name', 'Business name', { attr: 'autocomplete="organization"' }) + `<div class="f"><span class="lab" id="tl">What do you do?</span><div class="chips" role="group" aria-labelledby="tl">${C.TRADES.map(([id, n]) => `<button type="button" class="chip" data-trade="${id}" aria-pressed="${f.trade === id}">${n}</button>`).join('')}</div><p class="err" id="e-trade" hidden></p></div>${f.trade === 'other' ? inp('trade_other', 'In a few words', { attr: 'placeholder="Piano teacher"' }) : ''}` },
  { n: 'Contact', h: 'How do customers reach you?', own: ['phone', 'email', 'town', 'state', 'zip'], html: () => inp('contact', 'Your name', { attr: 'autocomplete="name"' }) + inp('phone', 'Phone customers should call', { type: 'tel', attr: 'autocomplete="tel" inputmode="tel"' }) + inp('email', 'Email for website messages', { type: 'email', attr: 'autocomplete="email"' })
    + inp('address', 'Street address', { hint: 'Leave it empty if you go to your customers. It will be on your site.', attr: 'autocomplete="street-address"' }) + `<div class="two">${inp('town', 'Town', { attr: 'autocomplete="address-level2"' })}<div class="two" style="grid-template-columns:1fr 1fr">${inp('state', 'State', { attr: 'autocomplete="address-level1" autocapitalize="characters" placeholder="MD"' })}${inp('zip', 'ZIP', { attr: 'autocomplete="postal-code" inputmode="numeric"' })}</div></div>`
    + inp('areas', 'Towns you serve', { hint: 'With commas in between.', attr: 'placeholder="Frederick, Walkersville"' }) },
  { n: 'Services', h: 'What do people hire you for?', own: ['services'], html: () => { const t = C.TRADES.find((x) => x[0] === f.trade), have = f.services.map((x) => x[0]), sug = (t ? t[2] : []).filter((x) => !have.includes(x));
    return `<p class="lead">Up to ${C.LIMITS.services}. The most important one first.</p>${sug.length && f.services.length < 6 ? `<div class="f"><span class="lab">Tap to add</span><div class="chips">${sug.map((x) => `<button type="button" class="chip" data-add="${esc(x)}">${esc(x)}</button>`).join('')}</div></div>` : ''}
<ul class="svcs" style="margin-top:16px">${f.services.map((x, i) => `<li><input aria-label="Service ${i + 1}" data-s="${i}" maxlength="60" value="${esc(x[0])}" placeholder="Name of the service"><button type="button" class="icon" data-del="${i}" aria-label="Remove ${esc(x[0] || 'service ' + (i + 1))}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button><input class="l2" aria-label="One line about service ${i + 1}" data-sl="${i}" maxlength="200" value="${esc(x[1])}" placeholder="One line about it (if you like)"></li>`).join('')}</ul>
${f.services.length < 6 ? '<button type="button" class="btn sm" id="addsvc" style="margin-top:12px">Add your own</button>' : ''}<p class="err" id="e-services" hidden></p>`; } },
  { n: 'Hours', h: 'When are you open?', own: ['hours'], html: () => `<div class="f"><label class="tick"><input type="checkbox" id="always" ${f.always ? 'checked' : ''}><span>Open day and night, every day</span></label></div>${f.always ? '' : `<div class="day dayh" aria-hidden="true"><span></span><span>Opens</span><span>Closes</span><span style="text-align:center">Closed</span></div>${f.days.map((d, i) => `<div class="day"><b>${C.DAYS[i][1]}</b>${d.closed ? '<span class="off">Closed</span>' : `<input type="time" data-o="${i}" value="${esc(d.open)}" aria-label="${C.DAYS[i][1]} opens"><input type="time" data-c="${i}" value="${esc(d.close)}" aria-label="${C.DAYS[i][1]} closes">`}<label class="tick"><input type="checkbox" data-x="${i}" ${d.closed ? 'checked' : ''} aria-label="${C.DAYS[i][1]} closed"></label></div>`).join('')}<button type="button" class="btn sm" id="same" style="margin-top:12px">Copy Monday to Friday</button>`}<p class="err" id="e-hours" hidden></p>` },
  { n: 'Words', h: 'Say it in your words', own: ['tagline', 'about'], html: () => inp('tagline', 'One line for the top of your site', { hint: 'What you do and what makes it easy to pick you.', attr: 'placeholder="Plumbing repairs with the price agreed first"' }) + inp('about', 'About you', { area: 1, hint: 'Two to five sentences. Who you are, how you work.' })
    + inp('proof', 'Licenses and awards', { area: 1, hint: 'Licensed, insured, awards, years in business: write it here with the number or the year. We check it before it goes on the site.' }) },
  { n: 'Look', h: 'Your address and your look', own: ['domain'], html: () => inp('domain', 'Web address you own', { attr: 'inputmode="url" autocapitalize="off" autocorrect="off" spellcheck="false" placeholder="joesdiner.com"' + (f.needdomain ? ' disabled' : '') }) + `<label class="tick"><input type="checkbox" id="need_domain" ${f.needdomain ? 'checked' : ''}><span>I don\u2019t have one yet. Help me register one in my own name.</span></label>
<div class="f"><span class="lab">Pick a direction</span><div class="look" role="group" aria-label="Look">${[['clean', '#fff', '#134a7c', '#50606f'], ['bold', '#12161c', '#5fc3e8', '#b3bfcc'], ['warm', '#fdf8f5', '#a8401f', '#6d554b']].map(([id, b, c, t]) => `<button type="button" data-look="${id}" aria-pressed="${f.style === id}"><i style="background:${b};--c:${c};--t:${t}"></i>${C.STYLES.find((x) => x[0] === id)[1]}</button>`).join('')}</div></div>
<div class="f"><span class="lab">What should the site bring you?</span><div class="chips" role="group" aria-label="Goal">${C.GOALS.map((g) => `<button type="button" class="chip" data-goal="${g}" aria-pressed="${f.goals === g}">${g[0].toUpperCase() + g.slice(1)}</button>`).join('')}</div></div><details style="margin-top:24px" ${C.LINKS.some((k) => f[k]) || f.like ? 'open' : ''}><summary>Add your Google page, Facebook or Instagram</summary>${inp('google_url', 'Your Google page', { hint: 'Open it in Google Maps, tap Share, copy the link.', attr: 'inputmode="url" autocapitalize="off"' })}${inp('facebook', 'Facebook page', { attr: 'inputmode="url" autocapitalize="off"' })}${inp('instagram', 'Instagram', { attr: 'autocapitalize="off" autocorrect="off" placeholder="@yourname"' })}${inp('like', 'A website you like', { hint: 'Any website, from any business.', attr: 'inputmode="url" autocapitalize="off"' })}</details>` },
  { n: 'Photos', h: 'Show your work', own: [], html: () => `<p class="lead">Your own photos sell better than any stock picture. Phone photos are fine.</p><div class="f"><span class="lab">Logo</span>${logo ? `<ul class="thumbs">${thumb(logo, 'logo')}</ul>` : '<label class="drop">Choose your logo<input type="file" id="logo" accept="image/*"></label>'}</div>
<div class="f"><span class="lab">Photos<span class="hint">Up to 12: jobs, team, shop, vehicle.</span></span>${photos.length < 12 ? '<label class="drop">Choose photos<input type="file" id="photos" accept="image/*" multiple></label>' : ''}<ul class="thumbs">${photos.map(thumb).join('')}</ul></div><p class="small soft" style="margin-top:16px">Only photos you took or may use. They stay on this phone until you send them, so add them last: they are gone if you close this page.</p>` },
  { n: 'Package', h: 'Which one fits?', own: ['package'], html: () => { const row = (id, pay, n, p) => `<label><input type="radio" name="pk" value="${id}|${pay}" ${f.package === id && (f.pay || '') === pay ? 'checked' : ''}><b>${n}</b><span>${p}</span></label>`;
    return `<p class="lead">Nothing is ordered yet. We go through it together first.</p><div class="f pick" role="radiogroup" aria-label="Package">${B.packages.map((k) => row(k.id, '', esc(k.name), `${k.from ? 'From ' : ''}${usd(k.setup)} once, then ${usd(k.monthly)} a month. ${{ starter: `Up to ${k.pages} pages, live in ${k.days} days.`, callengine: 'Your site, your Google profile kept fresh, review requests and a monthly report.', signature3d: 'Everything in Starter plus a 3D tour or 3D products.' }[k.id] || ''}`)
      + (k.id === 'starter' ? row('starter', 'no_upfront', `${esc(k.name)}, nothing upfront`, `${usd(B.no_upfront.monthly)} a month for ${B.no_upfront.months} months, then ${usd(B.care_plan.monthly)} a month.`) : '')).join('')}</div><p class="err" id="e-package" hidden></p>`; } },
  { n: 'Send', h: 'Check it and send it', own: [], html: sendHtml },
];
const thumb = (p, i) => `<li><img src="${esc(p.url)}" alt="${esc(p.name)}"><button type="button" data-rm="${i}" aria-label="Remove ${esc(p.name)}"><span aria-hidden="true">&times;</span></button></li>`;
const phone = (b) => sitePhone(intake(), b, { photo: photos[0] && photos[0].url, logo: logo && logo.url });
function sendHtml() {
  const it = intake(), bad = errs(), miss = C.missing(it), row = (t, v, i) => `<div><dt>${t}</dt><dd>${v || '<span class="soft">Empty</span>'}</dd><button type="button" class="btn quiet sm" data-go="${i}" aria-label="Change ${t.toLowerCase()}">Change</button></div>`;
  const pk = B.packages.find((k) => k.id === it.package);
  return `${bad.length ? `<div class="fix" role="alert"><h2>${bad.length === 1 ? 'One thing is missing' : `${bad.length} things are missing`}</h2>${bad.map((b) => `<button type="button" data-go="${Math.max(1, S.findIndex((s) => s.own.includes(b.field)))}">${esc(b.msg)}</button>`).join('')}</div>` : miss.length ? `<p class="lead">Ready to send. You can still add: ${esc(miss.join(', '))}.</p>` : '<p class="lead">Everything is here.</p>'}
<dl class="sum">${row('Business', esc([it.name, it.trade].filter(Boolean).join(', ')), 1)}${row('Contact', esc([it.contact, it.phone, it.email, it.town].filter(Boolean).join(', ')), 2)}${row('Services', esc(it.services.map((x) => x[0]).join(', ')), 3)}${row('Hours', esc(C.hoursNice(it.hours)), 4)}${row('Words', esc(it.tagline), 5)}${row('Web address', esc(it.domain || (it.needdomain ? 'Please help me get one' : '')), 6)}${row('Pictures', [logo && 'a logo', photos.length && `${photos.length} photo${photos.length > 1 ? 's' : ''}`].filter(Boolean).join(', '), 7)}${row('Package', esc(pk ? pk.name + (it.pay ? ', nothing upfront' : '') : ''), 8)}</dl>
<label class="tick" style="margin-top:16px"><input type="checkbox" id="confirmed" ${f.confirmed ? 'checked' : ''}><span>All of this is true, and I took the pictures or may use them.</span></label><p class="err" id="e-confirmed" hidden></p>
<div class="ways"><button type="submit" class="btn main">${canShare() ? 'Send everything' : 'Send by email'}</button>${canShare() ? '<button type="button" class="btn" id="mail">Send by email</button>' : ''}<button type="button" class="btn" id="copy">Copy as text</button><button type="button" class="btn quiet" id="file">Download as a file</button></div><p class="small soft" style="margin-top:12px" id="how">${canShare() ? 'Pick Mail or Messages in the next window. The pictures go along.' : 'Your mail app opens with everything written out. Attach your pictures to that email.'}${ME.email ? '' : ' Send it to the person who gave you this link.'}</p>`;
}

// ---- sending
function shareFiles(it) { const t = C.toFile(it), n = C.fileName(it), out = [new File([t], n.replace('.json', '.txt'), { type: 'text/plain' })]; if (logo) out.push(new File([logo.blob], logo.name, { type: logo.blob.type })); photos.forEach((p) => out.push(new File([p.blob], p.name, { type: p.blob.type }))); return out; }
function canShare() { try { return !!(navigator.share && navigator.canShare && matchMedia('(pointer:coarse)').matches && navigator.canShare({ files: [new File(['x'], 'x.txt', { type: 'text/plain' })] })); } catch { return false; } }
function ready() {
  tried = true; const bad = errs();
  if (bad.length) { draw(); const x = $('.fix'); if (x) x.scrollIntoView({ block: 'center' }); return null; }
  if (!f.confirmed) { const e = $('#e-confirmed'); e.textContent = 'Please tick this box first.'; e.hidden = false; $('#confirmed').focus(); return null; }
  return intake();
}
function mail(it) {
  const subj = `Website details: ${it.name}${it.code ? ` (${it.code})` : ''}`;
  location.href = `mailto:${encodeURIComponent(ME.email)}?subject=${encodeURIComponent(subj)}&body=${encodeURIComponent(C.toText(it))}`;
  $('#how').textContent = 'Your mail app is opening. Attach your pictures, then send. Nothing happened? Use "Copy as text" and paste it into an email.';
}
async function send() {
  const it = ready(); if (!it) return;
  if (!canShare()) return mail(it);
  try { await navigator.share({ files: shareFiles(it), title: `Website details: ${it.name}`, text: C.toText(it).split('\n--- client file')[0].trim() }); done(); } catch (e) { if (e && e.name !== 'AbortError') mail(it); }
}
function done() { $('#step').innerHTML = `<h1 tabindex="-1">Thank you, ${esc(intake().name)}</h1><p class="lead">If you sent it, it is on its way. We read it, call you with any question, and send you your own project page with the dates.</p><div class="ways"><button type="button" class="btn" data-go="9">Back to my answers</button><button type="button" class="btn quiet" id="wipe">Delete my answers from this phone</button></div>`; $('#nav').hidden = true; $('#step h1').focus(); }

/** a phone photo -> a jpeg under 2 MB (the size tools/client_deliver.py takes); a logo keeps its see-through background */
async function shrink(file, isLogo) {
  const url = URL.createObjectURL(file);
  try {
    const im = await new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = url; });
    const max = isLogo ? 1000 : 2000, k = Math.min(1, max / Math.max(im.naturalWidth || max, im.naturalHeight || max)), c = document.createElement('canvas');
    c.width = Math.max(1, Math.round((im.naturalWidth || max) * k)); c.height = Math.max(1, Math.round((im.naturalHeight || max) * k)); c.getContext('2d').drawImage(im, 0, 0, c.width, c.height);
    let blob = null; for (const ql of [0.86, 0.75, 0.6]) { blob = await new Promise((r) => c.toBlob(r, isLogo ? 'image/png' : 'image/jpeg', ql)); if (blob && blob.size < 1.9e6) break; }
    if (!blob || blob.size > 2097152) throw new Error('big');
    return { name: C.slug(file.name.replace(/\.[^.]+$/, '')) + (isLogo ? '.png' : '.jpg'), blob, url: URL.createObjectURL(blob) };
  } finally { URL.revokeObjectURL(url); }
}
async function take(files, isLogo) {
  let bad = 0; toast('Getting your pictures ready');
  for (const x of files) {
    try { const p = await shrink(x, isLogo); if (isLogo) logo = p; else if (photos.length < 12) { while (photos.some((y) => y.name === p.name)) p.name = p.name.replace(/(?:-(\d+))?\.jpg$/, (_, n) => `-${(+n || 1) + 1}.jpg`); photos.push(p); } } catch { bad++; }
  }
  if (at === 7) draw(); toast(bad ? `${bad} could not be opened. Try a JPG or PNG.` : 'Added');
}

// ---- drawing
function preview() { const b = at === 0 ? 2 : at < 3 ? 2 : at < 5 ? 3 : 4; $('#stage').innerHTML = phone(b); if ($('#sheet').open) $('#stage2').innerHTML = phone(b); }
function showErrs() {
  const own = S[at].own; $$('.err').forEach((e) => { e.hidden = true; }); $$('[aria-invalid]').forEach((e) => e.removeAttribute('aria-invalid'));
  let first = null;
  for (const b of errs()) { if (!own.includes(b.field)) continue; const e = $('#e-' + b.field), i = $('#' + b.field); if (!e || !e.hidden) continue; e.textContent = b.msg; e.hidden = false; if (i) { i.setAttribute('aria-invalid', 'true'); i.setAttribute('aria-describedby', e.id); } first = first || i || e; }
  return first;
}
function draw(focus) {
  const s = S[at]; $('#step').className = at ? '' : 'first'; $('#step').innerHTML = `<h1 tabindex="-1">${s.h}</h1>${s.html()}`;
  $('#nav').hidden = at === 0 || at === 9; $('#peek').hidden = at === 0; $('#next').textContent = at === 8 ? 'Check my answers' : 'Next';
  const p = $('#prog'); p.hidden = at === 0; p.setAttribute('aria-valuemax', '9'); p.setAttribute('aria-valuenow', String(at)); p.firstElementChild.style.transform = `scaleX(${at / 9})`;
  preview(); if (tried && at !== 9) showErrs();
  if (focus) { scrollTo(0, 0); $('#step h1').focus({ preventScroll: true }); }
}
function go(i, push = true) { at = i; tried = false; save(); if (push) history.pushState({ at }, ''); draw(true); }
$('#intake').addEventListener('submit', (e) => {
  e.preventDefault(); if (at === 9) return send(); if (at === 0) return go(1);
  const bad = showErrs(); tried = true; if (bad) { bad.scrollIntoView({ block: 'center' }); if (bad.focus) bad.focus({ preventScroll: true }); return; }
  go(at + 1);
});
addEventListener('popstate', (e) => { go(e.state && Number.isInteger(e.state.at) ? e.state.at : 0, false); });
$('#step').addEventListener('input', (e) => {
  const t = e.target, d = t.dataset;
  if (d.f) f[d.f] = t.value; else if (d.s) f.services[+d.s][0] = t.value; else if (d.sl) f.services[+d.sl][1] = t.value; else if (d.o) { f.days[+d.o].open = t.value; f.hoursTouched = true; } else if (d.c) { f.days[+d.c].close = t.value; f.hoursTouched = true; } else return;
  save(); preview(); if (tried) showErrs();
});
$('#step').addEventListener('change', (e) => {
  const t = e.target, d = t.dataset;
  if (d.x) { f.days[+d.x].closed = t.checked; f.hoursTouched = true; save(); draw(); $(`[data-x="${d.x}"]`).focus(); } else if (t.id === 'always') { f.always = t.checked; f.hoursTouched = true; save(); draw(); $('#always').focus(); } else if (t.id === 'need_domain') { f.needdomain = t.checked; if (t.checked) f.domain = ''; save(); draw(); $('#need_domain').focus(); } else if (t.id === 'confirmed') { f.confirmed = t.checked ? new Date().toLocaleDateString('en-CA') : ''; $('#e-confirmed').hidden = true; save(); } else if (t.name === 'pk') { const [id, pay] = t.value.split('|'); f.package = id; f.pay = pay; save(); } else if (t.id === 'logo') take([...t.files], true); else if (t.id === 'photos') take([...t.files], false);
});
$('#step').addEventListener('focusout', (e) => { if (e.target.id === 'phone' && C.phoneDigits(e.target.value)) { f.phone = e.target.value = C.cleanPhone(e.target.value); save(); preview(); } });
document.addEventListener('click', async (e) => {
  const b = e.target.closest('button'); if (!b) return; const d = b.dataset;
  const again = (sel) => { save(); draw(); const x = sel && $(sel); if (x) x.focus({ preventScroll: true }); };
  if (d.trade) { f.trade = d.trade; again(`[data-trade="${d.trade}"]`); } else if (d.goal) { f.goals = f.goals === d.goal ? '' : d.goal; again(`[data-goal="${d.goal}"]`); } else if (d.look) { f.style = d.look; again(`button[data-look="${d.look}"]`); } else if (d.add) { f.services.push([d.add, '']); again(`[data-sl="${f.services.length - 1}"]`); } else if (d.del) { f.services.splice(+d.del, 1); again('#addsvc'); } else if (d.rm) { if (d.rm === 'logo') logo = null; else photos.splice(+d.rm, 1); again(); } else if (d.go) go(+d.go);
  else if (b.id === 'wipe') { try { localStorage.removeItem(KEY); } catch { /* */ } location.replace(location.pathname); } else if (b.id === 'addsvc') { f.services.push(['', '']); again(`[data-s="${f.services.length - 1}"]`); } else if (b.id === 'same') { for (let i = 1; i < 5; i++) f.days[i] = { ...f.days[0] }; f.hoursTouched = true; again('#same'); toast('Monday to Friday are the same now'); } else if (b.id === 'back') { go(Math.max(0, at - 1)); } else if (b.id === 'peek') { $('#sheet').showModal(); preview(); } else if (b.id === 'close') $('#sheet').close();
  else if (b.id === 'copy' || b.id === 'file' || b.id === 'mail') { const it = ready(); if (!it) return; if (b.id === 'copy') copy(C.toText(it), 'Copied. Paste it into an email or a text.'); else if (b.id === 'mail') mail(it); else { download(C.fileName(it), C.toFile(it)); toast('Saved. Attach the file to an email.'); } }
});
$('#sheet').addEventListener('click', (e) => { if (e.target === e.currentTarget) e.currentTarget.close(); });

themeButton($('#theme'));
(async () => {
  try { B = await getJSON('../portal/book.json'); } catch { $('#step').innerHTML = '<h1>No connection</h1><p class="lead">Your answers are safe on this phone. Check your signal and open this page again.</p>'; return; }
  const m = /(?:^#|&)f=([^&]+)/.exec(location.hash);   // a form with our notes in it: what they typed themselves always wins
  if (m) { const k = await decodeIntake(m[1]); if (k) prefill(k); history.replaceState({ at }, '', location.pathname + location.search); }
  history.replaceState({ at }, ''); draw();
  ME = await brand(); const to = (q.get('to') || '').trim();
  if (!ME.email) { try { const j = await getJSON('../portal/portal.json'); if (C.emailOk(j.agency_email)) ME.email = String(j.agency_email).trim(); } catch { /* the person types the address */ } }
  if (C.emailOk(to)) ME.email = to;
  if (ME.name) $('#who').textContent = ME.name; if (at === 9) draw();
})();
window.__intake = { intake, errs };
