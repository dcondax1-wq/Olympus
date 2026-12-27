// Site maker: the phone page over engine.js. Everything stays on this device; nothing is sent anywhere.
import * as E from './engine.js?v=1';
const $ = (s) => document.querySelector(s), KEY = 'agency.sitemaker.v1';
const FIELDS = ['name', 'trade', 'phone', 'email', 'address', 'town', 'state', 'zip', 'hours', 'tagline', 'about', 'domain', 'license', 'booking_url'];
let bundle, samples = [], intake = {}, photos = [], logo = null, current = null, timer = 0, gen = 0;
const fonts = new Map(), now = new Date(), today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;

let toastT = 0;
function say(t) { const e = $('#toast'); e.textContent = t; e.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => e.classList.remove('on'), 2600); }
async function bytes(path) { const r = await fetch(path); if (!r.ok) throw new Error(path); return new Uint8Array(await r.arrayBuffer()); }
function dataUrl(b, type) { return new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = no; r.readAsDataURL(new Blob([b], { type })); }); }
// a font that did not arrive: the look shows in the phone's own letters, and the next drawing asks for it again
function font(f) { if (!fonts.has(f)) fonts.set(f, bytes(`fonts/${f}.woff2`).then((b) => dataUrl(b, 'font/woff2')).catch(() => { fonts.delete(f); return 'data:,'; })); return fonts.get(f); }

// ---------- one intake -> one site (files + pictures)
function site(look) { return E.siteFromIntake(intake, look, photos.map(({ src, alt, own_alt, w, h }) => ({ src, alt, own_alt, w, h })), logo ? logo.src : ''); }
// A page of the site as one self-contained document for a sandboxed frame. Links and forms talk to this page instead of leaving.
const BRIDGE = `(function(){var P=function(m){parent.postMessage(m,'*')};document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href]');if(!a)return;var h=a.getAttribute('href');if(h[0]==='#')return;e.preventDefault();P({site:h})},true);
document.addEventListener('submit',function(e){var f=e.target;if((f.getAttribute('method')||'get').toLowerCase()==='get'){e.preventDefault();P({site:f.getAttribute('action')+'?'+new URLSearchParams(new FormData(f)).toString()})}},true);
var h=HASH;if(h){var el=document.getElementById(h);if(el)el.scrollIntoView()}P({ready:1})})();`;
async function pageDoc(s, files, name, query = '', hash = '') {
  let html = files[name], css = files['site.css'];
  for (const f of E.fontsOf(s)) css = css.replace(`url(fonts/${f}.woff2)`, () => `url(${''}FONT_${f})`);
  const urls = await Promise.all(E.fontsOf(s).map((f) => font(f)));
  E.fontsOf(s).forEach((f, i) => { css = css.replace(`FONT_${f}`, () => urls[i]); });
  const js = files['site.js'].replace('location.search', () => JSON.stringify(query)) + BRIDGE.replace('HASH', () => JSON.stringify(hash).replace(/</g, '\\u003c'));
  html = html.replace(/<link rel="preload"[^>]*>\n/, '').replace(/<link rel="icon"[^>]*>\n/, '').replace(/<link rel="stylesheet"[^>]*>/, () => `<style>${css}</style>`).replace(/<script src="[^"]*site\.js" defer><\/script>/, () => `<script>${js}</script>`);
  for (const p of [...photos, ...(logo ? [logo] : [])]) html = html.split(`"${p.src}"`).join(`"${p.url}"`);
  return html;
}
function frame(title) { const f = document.createElement('iframe'); f.setAttribute('sandbox', 'allow-scripts'); f.title = title; return f; }

// ---------- the wall of 12 looks
function order() {
  const t = bundle.trades[E.tradeKey(String(intake.trade || ''))], good = [t.look, ...t.looks];
  return [...good, ...Object.keys(bundle.looks).filter((k) => !good.includes(k))].map((id, i) => ({ id, fit: i === 0 ? 'Best fit' : i < good.length ? 'Also good' : '' }));
}
const seen = new IntersectionObserver((es) => { for (const e of es) if (e.isIntersecting && e.target._load) { const f = e.target._load; e.target._load = null; f(); } }, { rootMargin: '400px' });
const fit = (pv) => pv.querySelectorAll('iframe').forEach((f) => { f.style.transform = `scale(${pv.clientWidth / 402})`; });
const sizes = new ResizeObserver((es) => es.forEach((e) => fit(e.target)));
function wall() {
  const g = ++gen, grid = $('#grid'), old = new Map([...grid.children].map((c) => [c.dataset.look, c]));
  let ok = true;
  try { site(''); } catch (e) { ok = false; }
  $('#wall-note').textContent = ok ? 'Tap one to walk through it' : 'Type the business name first';
  if (!ok) { grid.replaceChildren(); $('#ask').hidden = true; return; }
  grid.replaceChildren(...order().map(({ id, fit: badge }) => {
    const L = bundle.looks[id];
    let c = old.get(id);
    if (!c) {
      c = document.createElement('button'); c.type = 'button'; c.className = 'look'; c.dataset.look = id;
      c.innerHTML = '<span class="pv"></span><b></b><i></i>'; c.querySelector('b').textContent = L.label;
      c.addEventListener('click', () => open(id)); sizes.observe(c.firstChild);
    }
    c.querySelector('i').innerHTML = badge ? `<span class="fit">${badge}</span>` : ''; c.querySelector('i').append(badge ? '' : L.mood.split(/[:.]/)[0]);
    c.setAttribute('aria-label', `Open the look ${L.label}${badge ? ', ' + badge.toLowerCase() : ''}`);
    c.firstChild._load = async () => {
      const s = site(id), doc = await pageDoc(s, E.render(s, 'demo', { today }), 'index.html');
      if (g !== gen) return;
      const f = frame(''), prev = c.firstChild.querySelectorAll('iframe'); f.tabIndex = -1; f.setAttribute('aria-hidden', 'true');
      f.onload = () => { f.classList.add('in'); setTimeout(() => prev.forEach((p) => p.remove()), 260); };
      f.srcdoc = doc; c.firstChild.append(f); fit(c.firstChild);
    };
    seen.unobserve(c.firstChild); seen.observe(c.firstChild);
    return c;
  }));
  const td = E.todo(site('')).missing;
  $('#ask').hidden = !!intake.sample || !td.length;
  $('#ask ul').replaceChildren(...td.map((t) => { const li = document.createElement('li'); li.textContent = t; return li; }));
}

// ---------- walk through one site
const PAGE = { index: 'Home', services: 'Services', areas: 'Areas', reviews: 'Reviews', about: 'About', contact: 'Contact', privacy: 'Privacy', terms: 'Terms', accessibility: 'Accessibility', thanks: 'Thank-you page', 404: 'Page not found' };
function open(id) {
  const s = site(id), files = E.render(s, 'demo', { today });
  current = { id, s, files, page: 'index.html' };
  $('#v-look').textContent = bundle.looks[id].label;
  $('#v-page').replaceChildren(...Object.keys(files).filter((f) => f.endsWith('.html')).map((f) => { const o = document.createElement('option'); o.value = f; const k = f.slice(0, -5); o.textContent = PAGE[k] || s.services.find((x) => `service-${x.id}` === k)?.title || k; return o; }));
  $('#sheet').hidden = true;
  if (!$('#view').open) { $('#view').showModal(); history.pushState({ view: 1 }, ''); }
  go('index.html');
}
let step = 0;
async function go(href) {
  const m = /^\/?([\w-]+\.html)(?:\?([^#]*))?(?:#(.*))?$/.exec(href), n = ++step;
  if (!m || !current.files[m[1]]) { say(/^tel:/.test(href) ? `Calls ${current.s.phone} on the real site` : /maps/.test(href) ? 'Opens the map on the real site' : /^mailto:/.test(href) ? `Writes to ${current.s.email} on the real site` : 'Opens on the real site'); return; }
  current.page = m[1]; $('#v-page').value = m[1];
  const doc = await pageDoc(current.s, current.files, m[1], m[2] ? '?' + m[2] : '', m[3] ? decodeURIComponent(m[3]) : '');
  if (n !== step) return;
  const f = frame(`${current.s.name}, ${m[1]}`); f.srcdoc = doc; $('#stage').replaceChildren(f);
}
addEventListener('message', (e) => { const f = $('#stage iframe'); if (f && e.source === f.contentWindow && e.data && typeof e.data.site === 'string') go(e.data.site); });
function shut() { if ($('#view').open) $('#view').close(); $('#stage').replaceChildren(); current = null; }
addEventListener('popstate', shut);
$('#close').onclick = () => history.back();
$('#view').addEventListener('cancel', (e) => { e.preventDefault(); if (!$('#sheet').hidden) $('#sheet').hidden = true; else history.back(); });
$('#v-page').onchange = (e) => go(e.target.value);
document.querySelectorAll('.seg button').forEach((b) => { b.onclick = () => { document.querySelectorAll('.seg button').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); $('#stage').classList.toggle('phone', b.dataset.w === 'phone'); }; });
$('#stage').classList.add('phone');

// ---------- save
function download(blob, name) { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 30000); }
async function zipSite(mode) {
  const files = { ...E.render(current.s, mode, { today }) };
  for (const f of E.fontsOf(current.s)) { files[`fonts/${f}.woff2`] = await bytes(`fonts/${f}.woff2`); files[`fonts/${f}-OFL.txt`] = await bytes(`fonts/${f}-OFL.txt`); }
  for (const p of [...photos, ...(logo ? [logo] : [])]) files[p.src] = p.bytes;
  return E.zipBytes(files);
}
$('#save').onclick = () => {
  const s = current.s, n = Object.keys(current.files).filter((f) => f.endsWith('.html')).length;
  $('#s-text').textContent = `${s.name}: ${n} pages in the look ${bundle.looks[current.id].label}.`;
  const fake = /555\D?01\d\d|example\.(com|org|net)/i.test(JSON.stringify(intake));   // example details never go online
  $('#s-live').disabled = s.sample || fake; $('#s-live-t').textContent = s.sample ? 'Not for a made-up client.' : fake ? 'Still has example details (555 number or example.com). Change them first.' : 'Only after the client read it and said yes. The form sends, search engines may list it.';
  $('#sheet').hidden = false; $('#s-prev').focus();
};
$('#s-no').onclick = () => { $('#sheet').hidden = true; $('#save').focus(); };
for (const [id, mode] of [['#s-prev', 'demo'], ['#s-live', 'final']]) $(id).onclick = async () => {
  try { download(new Blob([await zipSite(mode)], { type: 'application/zip' }), `${current.s.slug}${mode === 'final' ? '-live' : ''}.zip`); say('Saved. Look in your downloads.'); } catch (e) { say('Not saved: no connection. Try again.'); }
};
$('#s-intake').onclick = () => { const out = { ...intake, look: current.id, photos: photos.map((p) => ({ data: p.url, alt: p.own_alt ? p.alt : '' })), logo: logo ? { data: logo.url } : '' }; download(new Blob([JSON.stringify(out, null, 1)], { type: 'application/json' }), `${current.s.slug}.json`); say('Client file saved.'); };

// ---------- the form
const lines = (rows, keys) => (Array.isArray(rows) ? rows : []).map((r) => { const v = typeof r === 'string' ? [r] : Array.isArray(r) ? r : keys.map((k) => r[k] || ''); return v.map((x) => String(x ?? '').trim()).join(' | ').replace(/(\s*\|\s*)+$/, ''); }).join('\n');
const split = (t) => t.split('\n').map((l) => l.split('|').map((x) => x.trim())).filter((r) => r[0]);
let ownColor = false;
function toForm() {
  const f = $('#form').elements;
  for (const k of FIELDS) f[k].value = intake[k] || '';
  f.services.value = lines(intake.services, ['title', 'line', 'details', 'price']);
  f.reviews.value = lines(intake.reviews, ['text', 'name', 'source']);
  f.areas.value = Array.isArray(intake.areas) ? intake.areas.join(', ') : intake.areas || '';
  const c = (intake.colors && intake.colors.accent) || intake.brand_color || '';
  ownColor = /^#[0-9a-f]{6}$/i.test(c); if (ownColor) f.color.value = c.toLowerCase();
  hoursNote();
}
function fromForm() {
  const f = $('#form').elements, x = { ...intake };
  delete x.sample; delete x._note; delete x.brand_color; delete x.colors;
  for (const k of FIELDS) x[k] = f[k].value.trim();
  x.services = split(f.services.value); x.reviews = split(f.reviews.value);
  x.areas = f.areas.value.split(/[,;\n]/).map((a) => a.trim()).filter(Boolean);
  if (ownColor) x.colors = { accent: f.color.value };
  intake = x;
}
function hoursNote() {
  const v = $('#form').elements.hours.value.trim(), h = E.parseHours(v), ok = h.ok || E.parseHours(E.hoursText(v)).ok;
  $('#hours-ok').textContent = !v || ok ? '' : 'Not clear yet, so the site will show it as you typed it. Try: Mon-Fri 8am-5pm, Sat closed';
}
function keep() { try { if (!intake.sample) localStorage.setItem(KEY, JSON.stringify(intake)); } catch (e) { /* private window */ } }
function who() {
  document.querySelectorAll('#samples button').forEach((b) => b.setAttribute('aria-pressed', String(b._x ? b._x === intake : !intake.sample)));
  $('#who-note').textContent = intake.sample ? `${intake.name} is made up. Change any detail and it becomes your client.` : 'Your client. Saved on this device only.';
}
$('#form').addEventListener('submit', (e) => e.preventDefault());
$('#form').addEventListener('input', (e) => {
  if (e.target.type === 'file') return;
  if (e.target.name === 'color') ownColor = true;
  if (e.target.name === 'hours') hoursNote();
  fromForm(); keep(); who(); clearTimeout(timer); timer = setTimeout(wall, 450);
});
$('#nocolor').onclick = () => { ownColor = false; fromForm(); keep(); who(); wall(); };
function use(x) { intake = x; toForm(); who(); wall(); }
$('#clear').onclick = () => { photos = []; logo = null; $('#photos').value = ''; $('#logo').value = ''; use({}); keep(); $('#form').elements.name.focus(); };
$('#paste').onclick = () => { $('#paste-e').textContent = ''; $('#pastebox').showModal(); };
$('#paste-ok').onclick = async (e) => {
  try {
    const x = JSON.parse($('#paste-t').value);
    if (!x || typeof x !== 'object' || Array.isArray(x) || !x.name) throw new Error('name');
    const pics = (Array.isArray(x.photos) ? x.photos : []).map((p) => (typeof p === 'string' ? { data: p } : p)).filter((p) => p && /^data:image\//.test(p.data || p.src || ''));
    photos = []; logo = null;
    for (const p of pics.slice(0, 6)) await addPhoto(await (await fetch(p.data || p.src)).blob(), p.alt || '');
    const lg = typeof x.logo === 'string' ? x.logo : x.logo && (x.logo.data || x.logo.src);
    if (/^data:image\//.test(lg || '')) logo = await shrink(await (await fetch(lg)).blob(), 600, 'image/png', 'img/logo.png');
    delete x.photos; delete x.logo; use(x); keep();
  } catch (err) { e.preventDefault(); $('#paste-e').textContent = 'That is not a full intake. It starts with { and has a "name".'; }
};

// ---------- pictures: made smaller here, never uploaded
async function shrink(blob, max, type, src) {
  const im = await createImageBitmap(blob), k = Math.min(1, max / Math.max(im.width, im.height)), c = document.createElement('canvas');
  c.width = Math.round(im.width * k); c.height = Math.round(im.height * k); c.getContext('2d').drawImage(im, 0, 0, c.width, c.height);
  const b = await new Promise((ok) => c.toBlob(ok, type, 0.8)), by = new Uint8Array(await b.arrayBuffer());
  return { src, bytes: by, url: await dataUrl(by, type), w: c.width, h: c.height };
}
async function addPhoto(blob, alt = '') { const n = photos.length + 1, p = await shrink(blob, 1600, 'image/jpeg', `img/photo-${n}.jpg`); photos.push({ ...p, alt: alt || `${intake.name || 'The business'}, photo ${n}`, own_alt: !!alt }); }
$('#photos').onchange = async (e) => { photos = []; let bad = 0; for (const f of [...e.target.files].slice(0, 6)) try { await addPhoto(f); } catch (x) { bad++; } $('#ph-note').textContent = `${photos.length} photos ready, ${Math.round(photos.reduce((a, p) => a + p.bytes.length, 0) / 1024)} KB together.${bad ? ` ${bad} could not be read.` : ''}`; wall(); };
$('#logo').onchange = async (e) => { try { logo = e.target.files[0] ? await shrink(e.target.files[0], 600, 'image/png', 'img/logo.png') : null; } catch (x) { logo = null; say('That logo could not be read.'); } wall(); };

// ---------- start
const ready = (async () => {
  try {
    const [b, s] = await Promise.all(['engine-data.json?v=1', 'samples.json?v=1'].map((u) => fetch(u).then((r) => { if (!r.ok) throw new Error(u); return r.json(); })));
    bundle = b; samples = s.samples; E.setBundle(bundle);
  } catch (e) { $('#wall-note').textContent = 'The looks did not load. Check the signal and open the page again.'; return; }
  $('#trades').append(...Object.entries(bundle.trades).filter(([k]) => k !== 'default').map(([, v]) => { const o = document.createElement('option'); o.value = v.label; return o; }));
  let mine = null;
  try { mine = JSON.parse(localStorage.getItem(KEY)); } catch (e) { mine = null; }
  const chip = (t, x) => { const c = document.createElement('button'); c.type = 'button'; c.textContent = t; c._x = x; c.onclick = () => { if (x) use(x); else { let m = {}; try { m = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { m = {}; } use(m); $('#formbox').open = true; } }; return c; };
  $('#samples').append(chip('Your client', null), ...samples.map((x) => chip(bundle.trades[E.tradeKey(x.trade)].label, x)));
  use(mine && mine.name ? mine : samples[0]);
})();
/* one client, every tool (../oneclient.js, agency captain 12-26) */
import { offer } from '../oneclient.js?v=1';
ready.then(() => offer('sitemaker', (j) => { use(j); keep(); }, 'main'));   // after the looks loaded, or his client would be drawn over by the sample
