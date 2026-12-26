/* AGENCY · CAMPAIGNS: the page. The words, the email and the checks live in mailcore.js; here: pick a trade, edit, check, save the pack.
   Nothing is sent from here and nothing leaves this browser. */
import * as M from './mailcore.js?v=1';
import { art } from './art.js?v=1';

const KEY = 'agency.email.v1', $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)], esc = M.esc;
const app = $('#app'), sheet = $('#sheet'), desk = matchMedia('(min-width: 1000px)'), calm = matchMedia('(prefers-reduced-motion: reduce)');
const I = (d) => `<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`;
const IC = {
  back: I('<path d="m14.5 6-6 6 6 6"/>'), next: I('<path d="m9.5 6 6 6-6 6"/>'), x: I('<path d="M6 6l12 12M18 6 6 18"/>'), undo: I('<path d="M9 7 4.5 11.5 9 16"/><path d="M5 11.5h9a5 5 0 0 1 0 10h-3"/>'),
  up: I('<path d="M12 19V5M6 11l6-6 6 6"/>'), down: I('<path d="M12 5v14M6 13l6 6 6-6"/>'), copy: I('<rect x="8" y="8" width="12" height="12" rx="2.5"/><path d="M16 5.5A2.5 2.5 0 0 0 13.5 4h-7A2.5 2.5 0 0 0 4 6.5v7A2.5 2.5 0 0 0 5.5 16"/>'),
  bin: I('<path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 12.5h9l1-12.5"/>'), pen: I('<path d="M5 19l1-4L16.5 4.5l3 3L9 18z"/>'), plus: I('<path d="M12 5v14M5 12h14"/>'), mail: I('<rect x="3.5" y="5.5" width="17" height="13" rx="2.5"/><path d="m4.5 7.5 7.5 6 7.5-6"/>'),
  text: I('<path d="M4 6.5A2.5 2.5 0 0 1 6.5 4h11A2.5 2.5 0 0 1 20 6.5v7a2.5 2.5 0 0 1-2.5 2.5H11l-5 4v-4A2.5 2.5 0 0 1 4 13.5z"/>'), ok: I('<path d="m5 12.5 4.5 4.5L19 7.5"/>'), stop: I('<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v5.5M12 16.300v.2"/>'), eye: I('<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.8"/>'),
  save: I('<path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/>'), page: I('<path d="M6 3.5h8l4 4v13H6z"/><path d="M9 12h6M9 16h6"/>'),
};
const BLOCKS = { hero: 'Headline and picture', head: 'Small heading', text: 'Paragraph', list: 'List', btn: 'Button', photo: 'Photo', rule: 'Line', sign: 'Sign-off' };

/* ---------- what is kept ---------- */
let db = { shops: [], cur: null };
try { const d = JSON.parse(localStorage.getItem(KEY)); if (d && Array.isArray(d.shops)) db = { cur: null, ...d, shops: d.shops.filter((s) => s && M.LOOKS[s.trade]) }; } catch (e) { /* storage blocked or broken: start clean */ }
function save() { try { localStorage.setItem(KEY, JSON.stringify(db)); return true; } catch (e) { say('This browser has no room left, so the last change is not kept'); return false; } }
let sayT = 0; function say(t) { const e = $('#say'); e.textContent = t; e.classList.add('on'); clearTimeout(sayT); sayT = setTimeout(() => e.classList.remove('on'), 2600); }

const S = { shop: null, flow: 'welcome', season: 'winter', at: 0, sel: { kind: 'msg' }, wide: true, dark: false, undo: [], platform: 'mailchimp', all: false };
const fid = () => (S.flow === 'seasonal' ? S.season : S.flow);
const msgs = () => (S.shop.edits || {})[fid()] || M.flowsOf(S.shop.trade)[fid()];
const msg = () => msgs()[S.at];
const shopName = () => S.shop.name || M.sampleName(S.shop.trade);
const checks = () => M.check(S.shop, fid(), msgs());

function snap() { S.undo.push({ shop: JSON.stringify(S.shop), flow: S.flow, season: S.season, at: S.at }); if (S.undo.length > 60) S.undo.shift(); const b = $('#undo'); if (b) b.disabled = false; }
/* change the messages of this flow (his own copy is made on the first change) */
function edit(fn, o = {}) { if (!o.quiet) snap(); const c = M.clone(msgs()); fn(c); S.shop.edits = S.shop.edits || {}; S.shop.edits[fid()] = c; save(); }
function undo() {
  const u = S.undo.pop(); if (!u) return;
  const old = JSON.parse(u.shop), i = db.shops.findIndex((s) => s.id === old.id); db.shops[i] = S.shop = old; S.flow = u.flow; S.season = u.season; S.at = u.at; save();
  if (S.sel.kind === 'block') S.sel = { kind: 'msg' }; closeSheet(); studio();
}

/* ---------- the wall ---------- */
const poster = (t, flow) => art(t, { flow, uid: 'w' + t + (flow || '') });
function wall() {
  document.title = 'Campaigns · Agency'; S.shop = null; closeSheet();
  const mine = db.shops.filter((s) => s.name);
  app.innerHTML = `<header class="bar"><a class="b" href="../../renaissance/agency.html" aria-label="Back to Agency">${IC.back}</a><h1>Campaigns</h1><span data-theme-slot></span></header>
  <div class="wall"><div class="lede"><h2>Emails and texts a shop can use this week</h2><p>Pick a trade. You get six ready flows, change what you like, and hand over the pack. Nothing is sent from here.</p></div>
  ${mine.length ? `<section class="mine" aria-label="Your shops"><h3>Your shops</h3>${mine.map((s) => `<button type="button" class="row1" data-shop="${esc(s.id)}"><span class="th">${art(s.trade, { accent: s.color, uid: 'm' + s.id })}</span><span><b>${esc(s.name)}</b><small>${M.LOOKS[s.trade].name}</small></span>${IC.next}</button>`).join('')}</section><h3>Start another</h3>` : ''}
  <div class="posters">${M.TRADES.map((t) => { const L = M.LOOKS[t]; return `<button type="button" class="poster" data-trade="${t}" style="background:${L.band};color:${L.on}"><b>${L.name}</b><span class="art">${poster(t)}</span></button>`; }).join('')}</div></div>`;
  slot(); scrollTo(0, 0);
}
let thm = null;   // theme.js makes one button; a redraw must not lose it
function slot() { const b = thm = $('#thm-btn') || thm, s = $('[data-theme-slot]'); if (b && s && b.parentNode !== s) s.appendChild(b); }
function openShop(shop, here) { S.shop = shop; S.flow = 'welcome'; S.at = 0; S.undo = []; S.sel = { kind: 'msg' }; db.cur = shop.id; const h = '#' + shop.id; if (location.hash !== h) history[here ? 'replaceState' : 'pushState'](here ? null : { in: 1 }, '', h); save(); }
function startTrade(t, here) { let s = db.shops.find((x) => x.trade === t && !x.name); if (!s) { s = { id: t + '-' + Date.now().toString(36), trade: t }; db.shops.push(s); } openShop(s, here); }
function go(fn, from) {   // the poster becomes the email's picture
  if (document.startViewTransition && !calm.matches && from) { from.classList.add('vt-art'); document.startViewTransition(() => { from.classList.remove('vt-art'); fn(); }).finished.then(settle, settle); } else fn();
}

const settle = () => dispatchEvent(new Event('resize'));   // the JARVIS button looks for a free spot again

/* ---------- the studio ---------- */
function studio() {
  const list = msgs(); S.at = Math.min(S.at, list.length - 1); document.title = shopName() + ' · Campaigns';
  const f = M.FLOWS.find((x) => x.id === S.flow);
  const line = `<div class="line" role="tablist" aria-label="Messages in this flow">${list.map((m, i) => `<button type="button" role="tab" class="stop ${m.kind === 'text' ? 't' : ''}" data-at="${i}" aria-selected="${i === S.at}"><i></i><b>${m.kind === 'text' ? 'Text' : 'Email'}</b><span>${M.dayWord(m.day, fid())}</span></button>`).join('')}<button type="button" class="addstop" data-do="addmsg" aria-label="Add a message">${IC.plus}</button></div>`;
  const seas = S.flow === 'seasonal' ? M.SEASONS.map((s) => `<button type="button" class="chip s" data-season="${s}" aria-pressed="${s === S.season}">${s[0].toUpperCase() + s.slice(1)}</button>`).join('') : '';
  const who = `<p class="who">${f.who}. ${f.stop}.</p>`;
  app.innerHTML = `<header class="bar"><button type="button" class="b" data-do="wall" aria-label="All trades">${IC.back}</button><h1><button type="button" data-do="shop" aria-label="${esc(shopName())}: business details"><span>${esc(shopName())}</span>${IC.pen}</button></h1><button type="button" class="b" id="undo" data-do="undo" aria-label="Undo" ${S.undo.length ? '' : 'disabled'}>${IC.undo}</button><span data-theme-slot></span></header>
  <div class="studio">
    <nav class="side" aria-label="Flows">${M.FLOWS.map((x) => `<button type="button" class="fl" data-flow="${x.id}" aria-expanded="${x.id === S.flow}">${x.name}<small>${x.id === 'seasonal' ? '4 seasons' : ((S.shop.edits || {})[x.id] || M.flowsOf(S.shop.trade)[x.id]).length}</small></button>${x.id === S.flow ? `<div class="open">${who}${seas ? `<div class="seas">${seas}</div>` : ''}${line}</div>` : ''}`).join('')}</nav>
    <section class="stage ${S.wide ? '' : 'phone'}" aria-label="The message"><div class="mob"><div class="flows" role="tablist" aria-label="Flows">${M.FLOWS.map((x) => `<button type="button" role="tab" class="chip" data-flow="${x.id}" aria-selected="${x.id === S.flow}">${x.name}</button>`).join('')}</div>${seas ? `<div class="flows">${seas}</div>` : ''}${who}${line}</div><div class="mid" id="mid"></div></section>
    <aside class="panel" id="panel" aria-label="Edit"></aside>
  </div>
  <div class="dock mobdock"></div>`;
  if (desk.matches) $('.mobdock').remove();
  slot(); stage(); dock(); if (desk.matches) panel();
  $$('.flows, .mob .line').forEach((r) => { const on = $('[aria-selected="true"],[aria-pressed="true"]', r); if (on && on.offsetLeft + on.offsetWidth > r.offsetLeft + r.clientWidth - 24) r.scrollLeft = on.offsetLeft - r.offsetLeft - 60; });
  settle();
}
function dock() {
  const n = checks().filter((c) => c.level === 'stop').length, html = `<button type="button" class="btn" data-do="check">Checks <span class="n ${n ? '' : 'ok'}">${n || '✓'}</span></button><button type="button" class="btn go" data-do="export">Save the pack</button>`;
  const d = $('.mobdock') || $('#pdock'); if (d) d.innerHTML = html;
}
const av = () => { const L = M.LOOKS[S.shop.trade]; return `<span class="av" style="background:${L.band};color:${L.on}" aria-hidden="true">${esc(shopName().replace(/^Sample /, '')[0].toUpperCase())}</span>`; };
const heroUrl = () => 'data:image/svg+xml,' + encodeURIComponent(art(S.shop.trade, { flow: fid(), accent: S.shop.color }));
let heroMemo = ['', ''];
const hero = () => { const k = [S.shop.trade, fid(), S.shop.color].join(); if (heroMemo[0] !== k) heroMemo = [k, heroUrl()]; return heroMemo[1]; };
const merge = (s) => esc(String(s || '')).replace(/\{(\w+)\}/g, (_, k) => esc({ name: M.PREVIEW_FIRST, shop: shopName(), ...Object.fromEntries(['city', 'phone', 'link'].map((x) => [x, M.fill(S.shop)[x]])) }[k] || ''));

function stage() {
  const m = msg(), mid = $('#mid');
  if (m.kind === 'text') {
    mid.innerHTML = `<div class="sms"><div class="top">${av()}${esc(shopName())}<br>${M.when(m, fid())}</div><button type="button" class="bub" data-do="msg" aria-label="Edit the text"></button><p class="meta"></p></div>`; smsPaint(); return;
  }
  mid.innerHTML = `<div class="viewbar"><div class="seg"><button type="button" data-view="wide" aria-pressed="${S.wide}">Computer</button><button type="button" data-view="phone" aria-pressed="${!S.wide}">Phone</button></div><button type="button" class="quiet" data-do="dark">${S.dark ? 'Show it in light mode' : 'Show it in dark mode'}</button></div>
  <button type="button" class="inbox" data-do="msg" aria-label="Edit the subject and preview line"></button><div class="paper"><iframe id="mail" title="The email" sandbox="allow-same-origin"></iframe></div>`;
  inboxPaint(); mailPaint();
}
function inboxPaint() { const m = msg(), b = $('.inbox'); if (b) b.innerHTML = `${av()}<span class="fr"><span>${esc(shopName())}</span></span><span class="su">${merge(m.subject)}</span><span class="pr">${merge(m.pre)}</span>${IC.pen}`; }
function smsPaint() {
  const m = msg(), b = $('.bub'); if (!b) return;
  const t = M.textOut(m, S.shop, { first: M.PREVIEW_FIRST }), p = M.parts(M.textOut(m, S.shop, { first: 'Samantha' })), end = t.slice(-M.STOP.length), link = M.fill(S.shop).link;
  b.innerHTML = esc(t.slice(0, -M.STOP.length)).replace(esc(link), (x) => `<u>${x}</u>`) + `<em>${end}</em>`;
  $('.sms .meta').innerHTML = `<b>${p.chars} letters, ${p.parts === 1 ? 'one text' : p.parts + ' texts'}.</b> ${p.parts === 1 ? 'A short link keeps it there.' : 'Cut it to 160 to pay for one.'} The name in front and the way out at the end are always there.`;
}
let ro = null;
function mailPaint() {
  const fr = $('#mail'); if (!fr) return;
  const html = M.renderEmail(msg(), S.shop, { edit: true, dark: S.dark, first: M.PREVIEW_FIRST, hero: hero(), mark: '#6259D9' });
  const size = () => { const d = fr.contentDocument; if (d && d.body) fr.style.height = Math.ceil(d.body.getBoundingClientRect().height) + 'px'; };
  const after = () => {
    const d = fr.contentDocument; if (!d || !d.body) return;
    d.documentElement.style.overflow = 'hidden'; $$('tr[data-i]', d).forEach((r) => { r.tabIndex = 0; r.setAttribute('role', 'button'); }); mark(); size(); $$('img', d).forEach((x) => { if (!x.complete) x.onload = size; });
  };
  if (fr.dataset.ready && fr.contentDocument && fr.contentDocument.body) { const n = new DOMParser().parseFromString(html, 'text/html'); fr.contentDocument.head.innerHTML = n.head.innerHTML; fr.contentDocument.body.replaceWith(fr.contentDocument.adoptNode(n.body)); after(); return; }
  fr.onload = () => {
    fr.dataset.ready = 1; after(); const d = fr.contentDocument;
    const hit = (e) => { const r = e.target.closest('tr[data-i]'); if (!r) return; e.preventDefault(); const i = r.dataset.i; if (i === 'shop' || i === 'foot') open({ kind: 'shop' }); else open({ kind: 'block', i: +i }); };
    d.addEventListener('click', hit); d.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') hit(e); if (e.key === 'Escape') closeSheet(); });
    if (ro) ro.disconnect(); ro = new ResizeObserver(size); ro.observe(fr.parentNode);
  };
  fr.srcdoc = html;
}
function mark() { const d = $('#mail') && $('#mail').contentDocument; if (d) $$('tr[data-i]', d).forEach((r) => r.classList.toggle('on', S.sel.kind === 'block' && r.dataset.i === String(S.sel.i))); }
/* after a small change: only what shows it */
function repaint() { if (msg().kind === 'text') smsPaint(); else { inboxPaint(); mailPaint(); } dock(); }

/* ---------- the panels ---------- */
const fld = (label, k, v, o = {}) => `<label class="fld">${label}${o.area ? `<textarea data-k="${k}" rows="${o.rows || 3}" maxlength="${o.max || 900}" ${o.ph ? `placeholder="${esc(o.ph)}"` : ''}>${esc(v || '')}</textarea>` : `<input data-k="${k}" type="${o.type || 'text'}" value="${esc(v == null ? '' : v)}" maxlength="${o.max || 200}" ${o.mode ? `inputmode="${o.mode}"` : ''} ${o.type === 'number' ? 'min="0" max="365"' : ''} autocomplete="off" ${o.ph ? `placeholder="${esc(o.ph)}"` : ''}>`}${o.help ? `<small>${o.help}</small>` : ''}</label>`;
const SW = ['#B4234F', '#BF2A22', '#A8432A', '#1F6B38', '#0B6B66', '#1C3FA8', '#10264A', '#1B1D22'];

const PANEL = {
  msg() {
    const m = msg(), n = msgs().length;
    const hours = Array.from({ length: m.kind === 'text' ? 12 : 15 }, (_, i) => i + (m.kind === 'text' ? 8 : 6));
    return { t: m.kind === 'text' ? 'This text' : 'This email', h: `
    ${m.kind === 'text' ? fld('Words', 'body', m.body, { area: 1, rows: 4, max: 600, help: '{name} is their first name, {link} is the booking page, {phone} is the phone number.' }) : fld('Subject', 'subject', m.subject, { max: 120 }) + fld('Preview line', 'pre', m.pre, { max: 160, help: 'The grey words next to the subject in the inbox.' })}
    <div class="two">${fld('Day', 'day', m.day, { type: 'number', mode: 'numeric' })}<label class="fld">Time<select data-k="hour">${hours.map((h) => `<option value="${h}" ${h === m.hour ? 'selected' : ''}>${M.clock(h)}</option>`).join('')}</select></label></div>
    ${m.kind === 'email' && S.shop.offer && S.shop.offer.on && !m.blocks.some((b) => b.to === 'rev') ? `<label class="tick"><input type="checkbox" data-k="nooffer" data-not ${m.nooffer ? '' : 'checked'}><span>Show the offer in this email</span></label>` : ''}
    ${m.kind === 'email' ? `<div class="grp"><h3>Parts</h3><div class="list">${m.blocks.map((b, i) => `<button type="button" class="it" data-block="${i}">${IC.pen}<span>${BLOCKS[b.type] || b.type}<small>${esc((b.t || (b.rows ? b.rows.map((r) => r.k || r.v).join(', ') : '') || (b.type === 'sign' ? shopName() : '')).replace(/^(.{56}\S*)\s.+$/s, '$1...'))}</small></span>${IC.next}</button>`).join('')}</div><button type="button" class="quiet" data-do="add">${IC.plus}Add a part</button></div>` : ''}
    <div class="acts">${m.kind === 'email' && !desk.matches ? `<button type="button" class="quiet" data-do="dark">${IC.eye}${S.dark ? 'Light mode' : 'Dark mode'}</button>` : ''}${(S.shop.edits || {})[fid()] ? `<button type="button" class="quiet" data-do="reset">${IC.undo}Back to the original words</button>` : ''}${n > 1 ? `<button type="button" class="quiet bad" data-do="delmsg">${IC.bin}Delete this ${m.kind}</button>` : ''}</div>` };
  },
  block() {
    const b = msg().blocks[S.sel.i]; if (!b) { S.sel = { kind: 'msg' }; return PANEL.msg(); }
    let h = '';
    if (b.type === 'hero') h = fld('Headline', 't', b.t, { area: 1, rows: 2, max: 90 }) + `<label class="tick"><input type="checkbox" data-k="noart" data-not ${b.noart ? '' : 'checked'}><span>Show the picture</span></label>`;
    else if (b.type === 'head') h = fld('Heading', 't', b.t, { max: 90 });
    else if (b.type === 'text') h = fld('Words', 't', b.t, { area: 1, rows: 5 });
    else if (b.type === 'list') h = b.rows.map((r, i) => `<div class="rowed"><div class="two"><label class="fld"><input data-row="${i}" data-k="k" value="${esc(r.k)}" maxlength="60" aria-label="Row ${i + 1}, bold words" placeholder="Bold words"></label><button type="button" class="x" data-delrow="${i}" aria-label="Delete row ${i + 1}">${IC.x}</button></div><label class="fld"><textarea data-row="${i}" data-k="v" rows="2" maxlength="300" aria-label="Row ${i + 1}, the text">${esc(r.v)}</textarea></label></div>`).join('') + `<button type="button" class="quiet" data-do="addrow">${IC.plus}Add a row</button>`;
    else if (b.type === 'btn') h = fld('Button words', 't', b.t, { max: 40 }) + `<label class="fld">It opens<select data-k="to">${[['link', 'The booking page'], ['tel', 'A phone call'], ['rev', 'The review page'], ['url', 'Another page']].map(([v, t]) => `<option value="${v}" ${v === (b.to || 'link') ? 'selected' : ''}>${t}</option>`).join('')}</select></label>` + (b.to === 'url' ? fld('Page address', 'url', b.url, { mode: 'url', ph: 'example.com/page' }) : '');
    else if (b.type === 'photo') h = `<label class="btn">${b.src ? 'Choose another photo' : 'Choose a photo'}<input type="file" accept="image/*" data-file="photo" class="sr-only"></label>` + fld('What the photo shows', 'alt', b.alt, { max: 140, help: 'Read out loud to people who cannot see it. Use real photos of the business only.' });
    else if (b.type === 'sign') h = `<p>The sign-off uses the name and the person from the business details.</p><button type="button" class="quiet" data-do="shop">${IC.pen}Open business details</button>`;
    else h = '<p>A thin line between two parts.</p>';
    return { t: BLOCKS[b.type], h: h + `<div class="acts"><button type="button" class="quiet" data-do="add">${IC.plus}Add a part below</button>${b.type === 'hero' ? '' : `<button type="button" class="quiet" data-do="dup">${IC.copy}Copy it</button><button type="button" class="quiet bad" data-do="del">${IC.bin}Delete</button>`}</div>`,
      tools: `<button type="button" class="b" data-do="mvup" aria-label="Move up" ${S.sel.i > 1 ? '' : 'disabled'}>${IC.up}</button><button type="button" class="b" data-do="mvdown" aria-label="Move down" ${S.sel.i > 0 && S.sel.i < msg().blocks.length - 1 ? '' : 'disabled'}>${IC.down}</button>`, low: 1 };
  },
  add() { return { t: 'Add a part', h: `<div class="list">${['text', 'head', 'list', 'btn', 'photo', 'rule'].map((t) => `<button type="button" class="it" data-add="${t}">${IC.plus}<span>${BLOCKS[t]}</span><span></span></button>`).join('')}</div>` }; },
  addmsg() { return { t: 'Add a message', h: `<div class="list"><button type="button" class="it" data-newmsg="email">${IC.mail}<span>Email</span><span></span></button><button type="button" class="it" data-newmsg="text">${IC.text}<span>Text<small>Only for people who agreed in writing</small></span><span></span></button></div>` }; },
  shop() {
    const s = S.shop, o = s.offer || {}, cols = [M.LOOKS[s.trade].accent, ...SW.filter((c) => c !== M.LOOKS[s.trade].accent)].slice(0, 8), cur = s.color || M.LOOKS[s.trade].accent;
    return { t: 'Business details', h: `<p>Used in every message. Kept in this browser only.</p>
    ${fld('Business name', 's.name', s.name, { max: 60, ph: M.sampleName(s.trade) })}
    <div class="two">${fld('Phone', 's.phone', s.phone, { mode: 'tel', max: 24, ph: M.SAMPLE.phone })}${fld('Town', 's.city', s.city, { max: 50, ph: M.SAMPLE.city })}</div>
    ${fld('Postal address', 's.address', s.address, { max: 140, ph: M.SAMPLE.address, help: 'US law wants it in every ad email. A PO box is fine.' })}
    ${fld('Email that sends and gets replies', 's.email', s.email, { type: 'email', max: 90, ph: M.SAMPLE.email })}
    ${fld('Page to book or ask', 's.link', s.link, { mode: 'url', max: 200, ph: 'example.com/book' })}
    ${fld('Review link', 's.review', s.review, { mode: 'url', max: 200, ph: 'From the Google Business Profile' })}
    <div class="grp"><h3>Make it theirs</h3>${fld('Who signs', 's.signer', s.signer, { max: 40, ph: 'First name of the owner' })}
    ${fld('One true line about the business', 's.line', s.line, { area: 1, rows: 2, max: 220, ph: 'Something the owner told you, in their words', help: 'Appears above the sign-off in every email. Leave it empty if you are not sure it is true.' })}
    <div class="fld">Button color<div class="sw" role="group" aria-label="Button color">${cols.map((c) => `<button type="button" style="background:${c}" data-color="${c}" aria-label="${c}" aria-pressed="${c.toLowerCase() === cur.toLowerCase()}"></button>`).join('')}<label aria-label="Another color">${IC.plus}<input type="color" data-color-in value="${esc(cur)}"></label></div></div>
    <div class="acts"><label class="quiet" style="cursor:pointer;position:relative">${IC.plus}${s.logo ? 'Change the logo' : 'Add a logo'}<input type="file" accept="image/*" data-file="logo" class="sr-only"></label>${s.logo ? `<button type="button" class="quiet bad" data-do="nologo">${IC.bin}Remove the logo</button>` : ''}</div></div>
    <div class="grp"><h3>Offer</h3><label class="tick"><input type="checkbox" data-k="s.offer.on" ${o.on ? 'checked' : ''}><span>Put an offer above the button. Only one the owner agreed to</span></label>
    <div class="grp" style="border:0;padding:0" id="offer" ${o.on ? '' : 'hidden'}>${fld('Offer', 's.offer.t', o.t, { max: 80, ph: '$20 off your first visit' })}<div class="two">${fld('Ends on', 's.offer.ends', o.ends, { type: 'date' })}${fld('Terms', 's.offer.terms', o.terms, { max: 120, ph: 'One per customer.' })}</div></div></div>
    <div class="grp"><h3>Texts</h3><label class="tick"><input type="checkbox" data-k="s.consent" ${s.consent ? 'checked' : ''}><span>Every number on the text list said yes in writing, and the owner has the proof</span></label></div>
    <div class="grp"><h3>From an intake form</h3>${fld('Paste the form email', 'paste', '', { area: 1, rows: 2, max: 9000, ph: 'The whole message is fine' })}<div class="acts"><button type="button" class="quiet" data-do="paste">Fill in from this</button><button type="button" class="quiet bad" data-do="delshop">${IC.bin}Delete this business</button></div></div>` };
  },
  check() {
    const c = checks(), a = c.filter((x) => x.go === 'ask'), stop = c.filter((x) => x.level === 'stop' && x.go !== 'ask'), look = c.filter((x) => x.level === 'look'), done = M.askFor(S.shop.trade, fid()).filter((q) => (S.shop.asks || {})[q]);
    const it = (x) => `<button type="button" class="it ${x.level === 'stop' ? 'stopx' : ''}" data-fix="${x.go}" data-n="${x.i == null ? '' : esc(x.i)}">${x.level === 'stop' ? IC.stop : IC.eye}<span>${esc(x.t)}</span>${IC.next}</button>`;
    return { t: 'Checks: ' + M.flowName(fid()), h: `${c.some((x) => x.level === 'stop') ? '' : `<p class="good" style="color:var(--positive)">${IC.ok}Ready to show the client</p>`}
    ${stop.length ? `<div class="list">${stop.map(it).join('')}</div>` : ''}
    ${a.length || done.length ? `<div class="grp"><h3>True for this business?</h3><div class="list">${[...done, ...a.map((x) => x.i)].map((q) => `<label class="tick"><input type="checkbox" data-ask="${esc(q)}" ${(S.shop.asks || {})[q] ? 'checked' : ''}><span>${esc(q)}</span></label>`).join('')}</div></div>` : ''}
    ${look.length ? `<div class="grp"><h3>Read again</h3><div class="list">${look.map(it).join('')}</div></div>` : ''}
    <p>Always in, and locked: the ad line, the postal address and the way out in every email, the name and STOP in every text. These checks are not legal advice.</p>` };
  },
  export() {
    const n = M.planFor(S.shop, S.all ? M.FLOWS.map((f) => f.id) : [S.flow]), e = n.reduce((a, p) => a + p.msgs.filter((m) => m.kind === 'email').length, 0), t = n.reduce((a, p) => a + p.msgs.filter((m) => m.kind === 'text').length, 0), open = n.map((p) => [p, M.check(S.shop, p.id, p.msgs).filter((c) => c.level === 'stop').length]).filter((x) => x[1]), m = msg();
    return { t: 'Save the pack', h: `<div class="fld">What<div class="seg"><button type="button" data-all="0" aria-pressed="${!S.all}">${M.flowName(S.flow)}</button><button type="button" data-all="1" aria-pressed="${S.all}">All six flows</button></div></div>
    <div class="fld">Made for<div class="seg">${Object.entries(M.PLATFORMS).map(([id, p]) => `<button type="button" data-pf="${id}" aria-pressed="${id === S.platform}">${p.name}</button>`).join('')}</div><small>${S.platform === 'plain' ? 'Drafts for your own mail app, one person at a time.' : `First names and the unsubscribe link in the way ${M.PLATFORMS[S.platform].name} wants them.`}</small></div>
    <button type="button" class="btn go" data-do="zip">${IC.save}Save ${e} email${e === 1 ? '' : 's'}${t ? ` and ${t} text${t === 1 ? '' : 's'}` : ''}</button>
    ${open.length ? `<p>These checks are still open, so the files say <b style="color:var(--text)">sample</b>:</p><div class="list">${open.map(([p, k]) => `<button type="button" class="it stopx" data-openflow="${p.id}">${IC.stop}<span>${esc(p.name)}<small>${M.count(k, 'thing')} to settle</small></span>${IC.next}</button>`).join('')}</div>` : ''}<p>In the pack: a page for the client to approve, the emails, the texts, the pictures, the schedule and a one-page how-to.</p>
    <div class="list">${`<button type="button" class="it" data-do="proof">${IC.page}<span>Open the approval page<small>Print it or save it as a PDF</small></span>${IC.next}</button>`}
    ${m.kind === 'email' ? `<button type="button" class="it" data-do="copyhtml">${IC.copy}<span>Copy this email as code</span><span></span></button>` : ''}<button type="button" class="it" data-do="copytext">${IC.copy}<span>Copy this ${m.kind === 'text' ? 'text' : 'email as plain words'}</span><span></span></button>
    <button type="button" class="it" data-do="draft">${m.kind === 'text' ? IC.text : IC.mail}<span>Open as a draft on this device<small>You choose who gets it, and you press send</small></span>${IC.next}</button></div>` };
  },
};
let lastFocus = null;
function open(sel) { S.sel = sel; if (desk.matches) { panel(); mark(); } else sheetUp(); }
function panel() { const p = $('#panel'); if (!p) return; const v = PANEL[S.sel.kind](); p.innerHTML = `<div class="ph"><h2>${v.t}</h2>${v.tools || ''}${S.sel.kind !== 'msg' ? `<button type="button" class="b" data-do="close" aria-label="Close">${IC.x}</button>` : ''}</div><div class="pb">${v.h}</div><div class="dock" id="pdock"></div>`; dock(); }
function sheetUp() {
  const v = PANEL[S.sel.kind](), was = !sheet.hidden; if (!was) lastFocus = document.activeElement;
  sheet.className = 'sheet' + (v.low ? ' low' : ''); sheet.innerHTML = `<div class="dim" data-do="close"></div><div class="in" role="dialog" aria-modal="true" aria-labelledby="sht"${was ? ' style="animation:none"' : ''}><div class="ph"><h2 id="sht" tabindex="-1">${v.t}</h2>${v.tools || ''}<button type="button" class="b" data-do="close" aria-label="Close">${IC.x}</button></div><div class="pb">${v.h}</div></div>`;
  sheet.hidden = false; app.inert = true; document.documentElement.style.overflow = v.low ? '' : 'hidden'; $('#sht').focus({ preventScroll: true }); mark(); if (S.sel.kind === 'block') bringUp();
}
/* the part he edits stays in view above the sheet */
function bringUp() {
  const fr = $('#mail'), d = fr && fr.contentDocument, r = d && $(`tr[data-i="${S.sel.i}"]`, d); if (!r) return;
  const y = fr.getBoundingClientRect().top + r.getBoundingClientRect().top + scrollY, h = Math.min(r.getBoundingClientRect().height, innerHeight * 0.34);
  document.querySelector('.studio').style.paddingBottom = '60vh'; scrollTo({ top: Math.max(0, y - Math.max(12, (innerHeight * 0.42 - h) / 2)), behavior: calm.matches ? 'auto' : 'smooth' });
}
function closeSheet() {
  if (desk.matches && S.shop) { S.sel = { kind: 'msg' }; panel(); mark(); return; }
  if (sheet.hidden) return; sheet.hidden = true; sheet.innerHTML = ''; app.inert = false; document.documentElement.style.overflow = ''; const st = $('.studio'); if (st) st.style.paddingBottom = '';
  S.sel = { kind: 'msg' }; mark(); if (lastFocus && lastFocus.isConnected) lastFocus.focus({ preventScroll: true });
}
const redraw = () => { if (desk.matches) panel(); else if (!sheet.hidden) sheetUp(); };

/* ---------- pictures and files ---------- */
const load = (src) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error('picture')); i.src = src; });
async function pic(trade, flow, accent) {
  const im = await load('data:image/svg+xml,' + encodeURIComponent(art(trade, { flow, accent }))), c = document.createElement('canvas'); c.width = 1200; c.height = 900; const g = c.getContext('2d'); g.drawImage(im, 0, 0, 1200, 900);
  const b = await new Promise((r) => c.toBlob(r, 'image/jpeg', 0.86)); return new Uint8Array(await b.arrayBuffer());
}
async function shrink(file, max, type) {
  const u = URL.createObjectURL(file); try { const im = await load(u), k = Math.min(1, max / Math.max(im.naturalWidth, im.naturalHeight)), c = document.createElement('canvas'); c.width = Math.round(im.naturalWidth * k); c.height = Math.round(im.naturalHeight * k); c.getContext('2d').drawImage(im, 0, 0, c.width, c.height); return c.toDataURL(type, 0.82); } finally { URL.revokeObjectURL(u); }
}
async function give(name, bytes, type) {
  const f = new File([bytes], name, { type });
  if (matchMedia('(pointer: coarse)').matches && navigator.canShare && navigator.canShare({ files: [f] })) { try { await navigator.share({ files: [f] }); return true; } catch (e) { if (e.name === 'AbortError') return false; } }
  const a = document.createElement('a'); a.href = URL.createObjectURL(f); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); return true;
}
const ids = () => (S.all ? M.FLOWS.map((f) => f.id) : [S.flow]);
const isSample = () => M.planFor(S.shop, ids()).some((p) => M.check(S.shop, p.id, p.msgs).some((c) => c.level === 'stop'));
async function clip(t, ok) { try { await navigator.clipboard.writeText(t); } catch (e) { const a = document.createElement('textarea'); a.value = t; a.style.cssText = 'position:fixed;opacity:0'; document.body.append(a); a.select(); document.execCommand('copy'); a.remove(); } say(ok); }

/* ---------- what a tap does ---------- */
const DO = {
  wall() { if (history.state && history.state.in) history.back(); else { history.replaceState(null, '', location.pathname); wall(); } },
  undo, close: closeSheet, shop: () => open({ kind: 'shop' }), msg: () => open({ kind: 'msg' }), check: () => open({ kind: 'check' }), export: () => open({ kind: 'export' }), addmsg: () => open({ kind: 'addmsg' }),
  add: () => open({ kind: 'add', i: S.sel.kind === 'block' ? S.sel.i : msg().blocks.length - 2 }),
  dark() { S.dark = !S.dark; closeSheet(); stage(); },
  reset() { snap(); delete S.shop.edits[fid()]; S.at = 0; save(); closeSheet(); studio(); say('The original words are back'); },
  delmsg() { edit((l) => l.splice(S.at, 1)); S.at = Math.max(0, S.at - 1); closeSheet(); studio(); say('Deleted. Undo is at the top'); },
  mvup: () => move(-1), mvdown: () => move(1),
  dup() { edit((l) => l[S.at].blocks.splice(S.sel.i + 1, 0, M.clone(l[S.at].blocks[S.sel.i]))); S.sel.i++; repaint(); redraw(); },
  del() { edit((l) => l[S.at].blocks.splice(S.sel.i, 1)); closeSheet(); repaint(); say('Deleted. Undo is at the top'); },
  addrow() { edit((l) => l[S.at].blocks[S.sel.i].rows.push({ k: '', v: '' })); repaint(); redraw(); const r = $$('[data-row][data-k="k"]').pop(); if (r) r.focus(); },
  nologo() { snap(); delete S.shop.logo; save(); repaint(); redraw(); },
  paste() {
    const t = ($('[data-k="paste"]') || {}).value || ''; let j = null; try { j = JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1)); } catch (e) { /* not a form */ }
    if (!j) { say('No form found in there. Paste the whole message'); return; }
    snap(); const g = (...k) => { for (const x of k) if (typeof j[x] === 'string' && j[x].trim()) return j[x].trim().slice(0, 200); return ''; };
    const m = { name: g('name', 'business', 'business_name'), phone: g('phone'), email: g('email'), city: g('town', 'city'), address: g('address', 'postal_address'), link: g('booking', 'booking_url', 'domain', 'site_url', 'website'), line: g('tagline'), signer: g('owner', 'contact') }; let n = 0;
    for (const k in m) if (m[k]) { S.shop[k] = m[k]; n++; } save(); studio(); redraw(); say(n ? `${n} details filled in. Check them` : 'Nothing in there I can use');
  },
  delshop() { const b = $('[data-do="delshop"]'); if (!b.dataset.sure) { b.dataset.sure = 1; b.lastChild.textContent = 'Tap again to delete it'; return; } db.shops = db.shops.filter((s) => s !== S.shop); db.cur = null; save(); closeSheet(); history.replaceState(null, '', location.pathname); wall(); say('Deleted'); },
  async zip() {
    const b = $('[data-do="zip"]'); b.disabled = true; b.lastChild.textContent = 'Drawing the pictures'; const name = M.slug(shopName()) + (S.all ? '-campaigns' : '-' + S.flow) + '.zip';
    try { const z = M.zip(await M.pack(S.shop, ids(), { platform: S.platform, pic, sample: isSample() })); if (await give(name, z, 'application/zip')) say('Saved. Open START-HERE first'); } catch (e) { say('The pack could not be made. Try one flow at a time'); } finally { redraw(); }
  },
  async proof() {
    const w = window.open('', '_blank'), plan = M.planFor(S.shop, ids()), im = {}; for (const p of plan) im[p.id] = 'data:image/jpeg;base64,' + M.b64(await pic(S.shop.trade, p.id, S.shop.color));
    const html = M.proofHtml(plan, S.shop, { sample: isSample(), frame: (p, m) => `<iframe class="f" title="Email" style="height:900px" srcdoc="${esc(M.renderEmail(m, S.shop, { first: M.PREVIEW_FIRST, hero: im[p.id], photo: (b) => b.src }))}" onload="this.style.height=this.contentDocument.documentElement.scrollHeight+'px'"></iframe>` });
    const u = URL.createObjectURL(new Blob([html], { type: 'text/html' })); if (w) w.location = u; else location.href = u; setTimeout(() => URL.revokeObjectURL(u), 120000);
  },
  copyhtml() { clip(M.renderEmail(msg(), S.shop, { platform: S.platform, hero: 'images/' + fid() + '.jpg', photo: (b) => b.src }), 'Copied. The picture is in the pack'); },
  copytext() { clip(msg().kind === 'text' ? M.textOut(msg(), S.shop, { platform: S.platform }) : M.renderPlain(msg(), S.shop, { platform: S.platform }), 'Copied'); },
  draft() { const m = msg(); location.href = m.kind === 'text' ? 'sms:?&body=' + encodeURIComponent(M.textOut(m, S.shop)) : 'mailto:?subject=' + encodeURIComponent(m.subject.replace(/\{name\}/g, '[first name]').replace(/\{shop\}/g, shopName())) + '&body=' + encodeURIComponent(M.renderPlain(m, S.shop)); },
};
function move(d) { const i = S.sel.i, j = i + d; if (j < 1 || j >= msg().blocks.length) return; edit((l) => { const b = l[S.at].blocks; [b[i], b[j]] = [b[j], b[i]]; }); S.sel.i = j; repaint(); redraw(); const k = $(`[data-do="${d < 0 ? 'mvup' : 'mvdown'}"]`); if (k && !k.disabled) k.focus(); }

document.addEventListener('click', (e) => {
  const t = e.target.closest('button,[data-do]'); if (!t || t.disabled) return; const d = t.dataset;
  if (d.do && DO[d.do]) DO[d.do]();
  else if (d.trade) go(() => { startTrade(d.trade); studio(); scrollTo(0, 0); }, $('.art', t));
  else if (d.shop) { openShop(db.shops.find((s) => s.id === d.shop)); studio(); scrollTo(0, 0); }
  else if (d.flow) { S.flow = d.flow; S.at = 0; S.sel = { kind: 'msg' }; studio(); }
  else if (d.season) { S.season = d.season; S.at = 0; S.sel = { kind: 'msg' }; studio(); }
  else if (d.at) { S.at = +d.at; S.sel = { kind: 'msg' }; studio(); }
  else if (d.view) { S.wide = d.view === 'wide'; $('.stage').classList.toggle('phone', !S.wide); $$('[data-view]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.view === d.view)); }
  else if (d.block) open({ kind: 'block', i: +d.block });
  else if (d.add) { const nb = { text: { type: 'text', t: 'Write your paragraph here.' }, head: { type: 'head', t: 'A small heading' }, list: { type: 'list', rows: [{ k: 'First', v: 'What it means' }] }, btn: { type: 'btn', t: 'Book a time', to: 'link' }, photo: { type: 'photo', src: '', alt: '' }, rule: { type: 'rule' } }[d.add], at = Math.max(1, (S.sel.i == null ? 0 : S.sel.i) + 1); edit((l) => l[S.at].blocks.splice(at, 0, nb)); repaint(); open({ kind: 'block', i: at }); }
  else if (d.newmsg) { const l = msgs(), day = l[l.length - 1].day + 3; edit((x) => x.push(d.newmsg === 'text' ? { kind: 'text', day, hour: 11, body: 'Hi {name}, ' } : { kind: 'email', day, hour: 9, subject: 'A new email', pre: '', blocks: [{ type: 'hero', t: 'Your headline' }, { type: 'text', t: 'Write your paragraph here.' }, { type: 'btn', t: 'Book a time', to: 'link' }, { type: 'sign' }] })); S.at = msgs().length - 1; closeSheet(); studio(); open({ kind: 'msg' }); }
  else if (d.delrow) { edit((l) => { const b = l[S.at].blocks[S.sel.i]; b.rows.splice(+d.delrow, 1); if (!b.rows.length) b.rows.push({ k: '', v: '' }); }); repaint(); redraw(); }
  else if (d.color) { snap(); S.shop.color = d.color === M.LOOKS[S.shop.trade].accent ? '' : d.color; save(); repaint(); $$('[data-color]').forEach((b) => b.setAttribute('aria-pressed', b === t)); }
  else if (d.all) { S.all = d.all === '1'; redraw(); }
  else if (d.openflow) { const q = M.SEASONS.includes(d.openflow); S.flow = q ? 'seasonal' : d.openflow; if (q) S.season = d.openflow; S.at = 0; closeSheet(); studio(); open({ kind: 'check' }); }
  else if (d.pf) { S.platform = d.pf; redraw(); }
  else if (d.fix) { if (d.fix === 'msg') { S.at = +d.n || 0; closeSheet(); studio(); open({ kind: 'msg' }); } else open({ kind: d.fix === 'shop' ? 'shop' : 'check' }); }
});
/* typing: one undo step per field */
let field = null;
document.addEventListener('focusin', (e) => { if (e.target.matches && e.target.matches('[data-k]')) field = null; });
document.addEventListener('input', (e) => {
  const t = e.target, k = t.dataset.k;
  if (t.dataset.colorIn != null) { if (field !== t) { snap(); field = t; } S.shop.color = t.value; save(); repaint(); return; }
  if (t.dataset.ask != null) { snap(); S.shop.asks = S.shop.asks || {}; if (t.checked) S.shop.asks[t.dataset.ask] = true; else delete S.shop.asks[t.dataset.ask]; save(); redraw(); dock(); const b = $$('[data-ask]').find((x) => x.dataset.ask === t.dataset.ask); if (b) b.focus({ preventScroll: true }); return; }
  if (!k || k === 'paste') return;
  if (field !== t) { snap(); field = t; }
  let v = t.type === 'checkbox' ? t.checked : t.value;
  if (k.startsWith('s.')) {
    const p = k.slice(2).split('.'); if (p[1]) { S.shop.offer = S.shop.offer || {}; S.shop.offer[p[1]] = v; } else S.shop[p[0]] = v;
    if (k === 's.offer.on') $('#offer').hidden = !v; if (k === 's.name') { const h = $('.bar h1 span'); if (h) h.textContent = shopName(); } save(); repaint(); return;
  }
  if (t.dataset.not != null) v = !v;
  if (k === 'day') v = Math.max(0, Math.min(365, parseInt(v, 10) || 0)); if (k === 'hour') v = +v;
  edit((l) => { const m = l[S.at]; if (S.sel.kind === 'block') { const b = m.blocks[S.sel.i]; if (t.dataset.row != null) b.rows[+t.dataset.row][k] = v; else b[k] = v; } else m[k] = v; }, { quiet: true });
  if (k === 'day' || k === 'hour') $$(`.stop[data-at="${S.at}"] span`).forEach((x) => { x.textContent = M.dayWord(msg().day, fid()); });
  repaint(); if (k === 'to') redraw();
});
document.addEventListener('change', async (e) => {
  const t = e.target, f = t.files && t.files[0]; if (!f || !t.dataset.file) return;
  try {
    if (t.dataset.file === 'logo') { const u = await shrink(f, 480, 'image/png'); snap(); S.shop.logo = u; } else { const u = await shrink(f, 1100, 'image/jpeg'); edit((l) => { l[S.at].blocks[S.sel.i].src = u; }); }
    if (save()) { repaint(); redraw(); } else DO.undo();
  } catch (x) { say('That picture could not be opened. Try a JPG or PNG'); }
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') closeSheet();
  if ((e.metaKey || e.ctrlKey) && e.key === 'z' && !/INPUT|TEXTAREA/.test(document.activeElement.tagName) && S.shop) { e.preventDefault(); undo(); }
  if (e.target.getAttribute && e.target.getAttribute('role') === 'tab' && /Arrow(Left|Right|Up|Down)/.test(e.key)) { const l = $$('[role="tab"]', e.target.parentNode), n = l[(l.indexOf(e.target) + (/Right|Down/.test(e.key) ? 1 : -1) + l.length) % l.length]; if (n) { e.preventDefault(); const q = n.dataset.at != null ? `[data-at="${n.dataset.at}"]` : `[role="tab"][data-flow="${n.dataset.flow}"]`; n.click(); const m = $$(q).find((x) => x.offsetParent); if (m) m.focus(); } }
});
function route() { const s = db.shops.find((x) => '#' + x.id === location.hash); if (s) { if (S.shop !== s) { S.shop = s; S.flow = 'welcome'; S.at = 0; S.undo = []; S.sel = { kind: 'msg' }; } studio(); } else if (M.LOOKS[location.hash.slice(1)]) { startTrade(location.hash.slice(1), true); studio(); } else wall(); }
addEventListener('popstate', () => { sheet.hidden = true; sheet.innerHTML = ''; app.inert = false; document.documentElement.style.overflow = ''; route(); });
desk.addEventListener('change', () => { if (S.shop) { sheet.hidden = true; sheet.innerHTML = ''; app.inert = false; document.documentElement.style.overflow = ''; studio(); } });
route();
if (document.readyState !== 'complete') addEventListener('load', slot);

/* one client, every tool (../oneclient.js, agency captain 12-26) */
import { offer } from '../oneclient.js?v=1';
const LOOK_OF = [[/dent/i, 'dentist'], [/hvac|heat|cool|air cond/i, 'hvac'], [/barber|hair|salon/i, 'barber'], [/auto|car|mechanic|detail/i, 'auto'], [/landscap|lawn|garden|tree/i, 'landscaping'], [/cafe|coffee|restaurant|diner/i, 'cafe'],
  [/gym|fitness|yoga/i, 'gym'], [/law|attorney/i, 'law'], [/groom|pet|dog/i, 'grooming'], [/spa|aesthet|beauty/i, 'medspa'], [/baker|cake/i, 'bakery']];
offer('email', (j) => {
  let s = db.shops.find((x) => x.name === j.name);
  if (!s) { const t = String(j.trade || ''), k = LOOK_OF.find((x) => x[0].test(t)), trade = k ? k[1] : 'contractor'; s = { id: trade + '-' + Date.now().toString(36), trade, name: j.name }; db.shops.push(s); }
  for (const [k, v] of Object.entries({ phone: j.phone, email: j.email, city: j.town, address: j.address, link: j.domain, line: j.tagline })) if (v && !s[k]) s[k] = String(v).slice(0, 200);
  save(); openShop(s); studio();
});
