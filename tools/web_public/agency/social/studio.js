/* SOCIAL STUDIO, the page (a-social 12-26). Draws the month, keeps the client on this phone, makes the pack. Sends nothing. */
import { TRADES, LOOK, loadFonts } from './look.js?v=1';
import { render, defaultLook, FORMATS, KIND, LAYOUTS, palette, slideCount, renderSlide, reelScenes, renderReel, reelMs } from './art.js?v=1';
import { drawProp, propNames, HOLIDAY_ART } from './props.js?v=1';
import * as C from './core.js?v=1';

const $ = s => document.querySelector(s), KEY = 'agency.social.v1', LEN = 6000;
const el = (t, a = {}, ...kids) => { const n = document.createElement(t); for (const k in a) { const v = a[k]; if (v == null || v === false) continue; if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else if (k === 'text') n.textContent = v; else if (k === 'cls') n.className = v; else n.setAttribute(k, v === true ? '' : v); } for (const c of kids.flat()) if (c != null) n.append(c); return n; };
const icon = d => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); p.setAttribute('d', d); s.append(p); return s; };
const X = 'M6 6l12 12M18 6L6 18', PLAY = 'M8 5l11 7-11 7z', PAUSE = 'M8 5v14M16 5v14', calm = matchMedia('(prefers-reduced-motion: reduce)');

/* ---- what this phone keeps ---- */
const SAMPLE = { barber: 'Northside Barbers', salon: 'Willow Street Hair', restaurant: 'Mill Street Kitchen', cafe: 'Corner Cup', bakery: 'First Tray Bakery', plumber: 'Riverbend Plumbing', roofer: 'Ridgeline Roofing', landscaper: 'Greenrow Landscapes', auto: 'Station Road Auto', gym: 'Ironyard Gym', dentist: 'Maple Dental', medspa: 'Stillwater Skin', groomer: 'Good Dog Grooming', law: 'Hale Law Office' };
const slug = s => String(s).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const sample = t => ({ id: 'sample-' + t, sample: true, trade: t, name: SAMPLE[t], city: 'Frederick, MD', phone: '(301) 555-0142', site: slug(SAMPLE[t]).replace(/-/g, '') + '.example', set: 0, answers: {}, months: {} });
let S; try { S = JSON.parse(localStorage.getItem(KEY)); } catch (e) { /* */ } if (!S || !Array.isArray(S.clients)) S = { v: 1, cur: 'sample-barber', clients: [], view: 'feed' };
const client = () => { let c = S.clients.find(x => x.id === S.cur); if (!c) { const t = String(S.cur).replace('sample-', ''); c = sample(LOOK[t] ? t : 'barber'); S.clients.push(c); S.cur = c.id; } return c; };
let saveBad = false; const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { if (!saveBad) { saveBad = true; toast('This browser is not keeping changes. Download the pack before you leave.'); } } };
const month = () => { const c = client(); return c.months[ym] || (c.months[ym] = { n: 12, edits: {} }); };
let ym = /^\d{4}-\d\d$/.test(S.ym || '') && S.ym >= C.shift(C.nextMonth(), -1) ? S.ym : C.nextMonth(), posts = [], pack, common, logo = null, toastT;
function toast(s) { const t = $('#toast'); t.textContent = s; t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('on'), 3200); }

/* photos live in IndexedDB: too big for localStorage, and they never leave the phone */
const db = new Promise(r => { try { const q = indexedDB.open('agency.social', 1); q.onupgradeneeded = () => q.result.createObjectStore('photos'); q.onsuccess = () => r(q.result); q.onerror = () => r(null); } catch (e) { r(null); } });
const idb = async (mode, f) => { const d = await db; if (!d) return null; return new Promise(r => { const t = d.transaction('photos', mode), q = f(t.objectStore('photos')); q.onsuccess = () => r(q.result); q.onerror = () => r(null); }); };
const photos = new Map(), pkey = p => client().id + '|' + p.id;
const toImg = src => new Promise((r, x) => { const i = new Image(); i.onload = () => r(i); i.onerror = x; i.src = src; });
async function shrink(file, max, type) { const u = URL.createObjectURL(file); try { const im = await toImg(u), k = Math.min(1, max / Math.max(im.naturalWidth, im.naturalHeight)), c = document.createElement('canvas'); c.width = Math.max(1, im.naturalWidth * k); c.height = Math.max(1, im.naturalHeight * k); c.getContext('2d').drawImage(im, 0, 0, c.width, c.height); return c.toDataURL(type, .86); } finally { URL.revokeObjectURL(u); } }

const cache = {}; const getJson = async n => cache[n] || (cache[n] = await fetch('packs/' + n + '.json?v=1').then(r => { if (!r.ok) throw Error(r.status); return r.json(); }));
const opt = p => ({ photo: photos.get(pkey(p)), logo });
function draw(cv, p, fmt = 'feed', T = null, width) { const [w, h] = FORMATS[fmt], W = width || w; if (cv.width !== Math.round(W)) { cv.width = Math.round(W); cv.height = Math.round(W * h / w); } const g = cv.getContext('2d'); g.setTransform(cv.width / w, 0, 0, cv.height / h, 0, 0); render(g, w, h, p, client(), T, opt(p)); }
const thumb = (p, cssw) => { const cv = el('canvas', { 'aria-hidden': 'true' }); draw(cv, p, 'feed', null, Math.min(720, cssw * Math.min(3, devicePixelRatio || 1))); return cv; };

function build() {
  const b = client(), M = month(); posts = C.plan(pack, common, b, ym, M.n || 12);
  posts = posts.map((p, i) => { const e = M.edits[p.id] || {}, q = e.x ? C.fill({ ...p, ask: undefined, shot: undefined, li: undefined, ...e.x }, pack, common, b, i) : p; const o = { ...q, ...(e.h != null ? { h: e.h } : {}), ...(e.cap != null ? { cap: e.cap } : {}), ok: !!e.ok, posted: !!e.posted }; o.look = { ...defaultLook(p, i, b), ...(e.look || {}) }; if (e.x && e.x.li && o.look.layout !== 'list') o.look.layout = 'list'; return o; });
}
const edit = p => { const M = month(); return M.edits[p.id] || (M.edits[p.id] = {}); };

/* ---- the page ---- */
async function load() {
  const b = client(); $('#grid').setAttribute('aria-busy', 'true');
  try { [common, pack] = await Promise.all([getJson('common'), getJson(b.trade)]); } catch (e) { $('#grid').className = ''; $('#grid').replaceChildren(el('div', { cls: 'card' }, el('p', { text: 'The words for this trade did not load. Check the signal.' }), el('button', { cls: 'b2', style: 'margin-top:12px', onclick: load, text: 'Try again' }))); return; }
  await loadFonts(LOOK[b.trade].face); logo = b.logo ? await toImg(b.logo).catch(() => null) : null; build();
  await Promise.all(posts.map(async p => { const k = pkey(p); if (photos.has(k)) return; const d = await idb('readonly', s => s.get(k)); if (d) { const im = await toImg(d).catch(() => null); if (im) photos.set(k, im); } }));
  paint(); $('#grid').removeAttribute('aria-busy');
}
function badge(p) { return p.posted ? el('i', { cls: 'ok', text: 'Posted' }) : C.waiting(p, client()) ? el('i', { text: 'Ask' }) : p.ok ? el('i', { cls: 'ok', text: 'OK' }) : null; }
const label = p => `${C.dayName(p.date, true)}: ${C.plain(p.h)}. ${KIND[p.k]}${C.waiting(p, client()) ? '. Ask the client first' : ''}`;
function paint() {
  const b = client(), [y, m] = ym.split('-').map(Number), G = $('#grid'); $('#mon').textContent = C.MONTHS[m - 1] + ' ' + y;
  $('#who').replaceChildren(...[b.sample && el('span', { cls: 'pill', text: 'Sample' }), el('span', { text: b.sample ? `${b.name} is made up. Put a real client in below.` : `${b.name}, ${b.city}` })].filter(Boolean));
  document.querySelectorAll('[data-view]').forEach(x => x.setAttribute('aria-pressed', String(x.dataset.view === (S.view || 'feed')))); const wide = innerWidth >= 1080;
  if (S.view === 'cal') {
    G.className = 'cal'; const first = (new Date(Date.UTC(y, m - 1, 1)).getUTCDay()), last = new Date(Date.UTC(y, m, 0)).getUTCDate(), out = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map(t => el('div', { cls: 'dow', text: t })); for (let i = 0; i < first; i++) out.push(el('div', { cls: 'off' }));
    for (let d = 1; d <= last; d++) { const iso = ym + '-' + String(d).padStart(2, '0'), P = posts.filter(p => p.date === iso); if (!P.length) out.push(el('div', { cls: 'none', text: d })); P.forEach(p => out.push(el('button', { type: 'button', cls: 'd', 'aria-label': label(p), onclick: () => open(p.id) }, el('span', { cls: 'p' }, thumb(p, wide ? 130 : 72), badge(p)), el('b', { text: C.plain(p.h) }), el('span', { text: (wide ? C.dayName(p.date).split(', ')[1] : C.dayName(p.date)) + ', ' + C.nice(p.time) }), el('em', { text: p.holName || KIND[p.k] })))); }
    G.replaceChildren(...out);
  } else { G.className = 'feed'; G.replaceChildren(...posts.map(p => { const cv = thumb(p, wide ? 240 : innerWidth / 3), n = el('button', { type: 'button', cls: 'p', 'aria-label': label(p), onclick: () => open(p.id) }, cv, badge(p)); hover(n, cv, p); return n; })); }
  side(); reelCard(); dock();
}
/* a mouse over a post plays its clip once */
function hover(n, cv, p) { if (!matchMedia('(hover: hover)').matches) return; let on = 0; n.addEventListener('mouseenter', () => { if (calm.matches) return; on = performance.now(); const w = cv.width, step = t => { if (!on || !cv.isConnected) return; const T = Math.max(0, t - on) / LEN; if (T >= 1) { on = 0; draw(cv, p, 'feed', null, w); return; } draw(cv, p, 'feed', T, w); requestAnimationFrame(step); }; requestAnimationFrame(step); }); n.addEventListener('mouseleave', () => { if (on) { on = 0; draw(cv, p, 'feed', null, cv.width); } }); }
function dock() { const w = posts.filter(p => C.waiting(p, client())).length, ok = posts.filter(p => p.posted).length; $('#cnt').textContent = posts.length + ' posts'; $('#cntSub').textContent = ok ? ok + ' posted' : w ? w + (w === 1 ? ' needs' : ' need') + ' a yes first' : 'Ready to send'; }
function answer(q, a) { const A = client().answers; if (A[q] === a) delete A[q]; else A[q] = a; save(); build(); paint(); }
const yn = (q, a, after) => el('div', { cls: 'yn' }, ['yes', 'no'].map(v => el('button', { type: 'button', 'aria-pressed': String(a === v), text: v === 'yes' ? 'Yes' : 'No, change it', onclick: () => { answer(q, v); if (after) after(v); } })));
function side() {
  const b = client(), Q = C.questions(posts, b), A = $('#asks'); $('#askSub').textContent = Q.length ? 'These posts say something only the client knows. No swaps the post for another one.' : 'Nothing to ask this month.'; A.replaceChildren(...Q.map(x => el('div', { cls: 'q' }, el('p', { text: x.q }), yn(x.q, x.a))));
  const today = new Date(), iso = new Date(today - today.getTimezoneOffset() * 6e4).toISOString().slice(0, 10), up = posts.filter(p => !p.posted).sort((a, z) => (a.date < iso) - (z.date < iso) || (a.date < z.date ? -1 : 1)).slice(0, 4); $('#due').replaceChildren(...(up.length ? up.map(p => el('button', { type: 'button', cls: 'due', onclick: () => open(p.id) }, el('span', { cls: 'p' }, thumb(p, 44)), el('span', {}, el('b', { text: C.plain(p.h) }), el('span', { text: C.dayName(p.date) + ', ' + C.nice(p.time) })))) : [el('p', { cls: 'mut', text: 'The whole month is posted.' })])); form();
}
function form() {
  const b = client(), F = $('#form'); $('#detSub').textContent = b.sample ? 'Add a real one' : b.name; if (F.contains(document.activeElement) && document.activeElement.matches('input[type=text],input[type=tel]')) return;
  const inp = (k, t, ph, type = 'text', ac = 'off') => el('label', {}, t, el('input', { type, value: b.sample ? '' : b[k] || '', placeholder: ph, autocomplete: ac, onchange: e => { const v = e.target.value.trim(); const c = own(); c[k] = k === 'site' ? v.replace(/^https?:\/\//, '').replace(/\/$/, '') : v; save(); load(); } }));
  const L = LOOK[b.trade].sets, pal = palette(b), real = S.clients.filter(c => !c.sample);
  F.replaceChildren(...[real.length ? el('label', {}, 'Client', el('select', { onchange: e => { if (e.target.value === '+') { S.cur = 'sample-' + b.trade; } else S.cur = e.target.value; save(); trades(); load(); } }, ...real.map(c => el('option', { value: c.id, selected: c.id === b.id, text: c.name || 'No name yet' })), el('option', { value: '+', selected: b.sample, text: '+ New client' }))) : null,
    inp('name', 'Business name', b.name), inp('city', 'Town and state', 'Frederick, MD'), inp('phone', 'Phone', b.phone, 'tel'), inp('site', 'Website', b.site),
    el('fieldset', {}, el('legend', { text: 'Colors' }), el('div', { cls: 'sets' }, L.map((s, i) => { const q = el('button', { type: 'button', 'aria-label': s[0], title: s[0], 'aria-pressed': String((b.set || 0) === i && !b.colors), onclick: () => { b.set = i; delete b.colors; save(); trades(); load(); } }); s.slice(1).forEach(c => { const z = el('span'); z.style.background = c; q.append(z); }); return q; })),
      el('div', { cls: 'cols4' }, [['main', 'Main'], ['ink', 'Dark'], ['bg', 'Light'], ['soft', 'Extra']].map(([k, t]) => el('label', {}, t, el('input', { type: 'color', value: pal[k], onchange: e => { b.colors = { ...pal, [k]: e.target.value }; save(); load(); } }))))),
    el('div', { cls: 'row' }, pick('image/*', b.logo ? 'Change logo' : 'Add logo', async f => { const c = own(); c.logo = await shrink(f, 420, 'image/png'); save(); load(); }), b.logo ? el('button', { type: 'button', cls: 'b2', text: 'Remove logo', onclick: () => { delete b.logo; save(); load(); } }) : null),
    el('label', {}, 'Posts this month', el('select', { onchange: e => { month().n = +e.target.value; save(); build(); paint(); } }, [12, 16, 20].map(n => el('option', { value: n, selected: (month().n || 12) === n, text: n + ' posts' })))),
    b.sample ? null : el('button', { type: 'button', cls: 'b2 x', text: 'Delete this client', onclick: () => { if (!confirm('Delete ' + (b.name || 'this client') + ' and every edit on this phone?')) return; S.clients = S.clients.filter(c => c !== b); S.cur = 'sample-' + b.trade; idb('readwrite', s => s.delete(IDBKeyRange.bound(b.id + '|', b.id + '|\uffff'))); save(); load(); } })].filter(Boolean));
}
/* the first real detail turns the sample into a client of his own */
function own() { const b = client(); if (!b.sample) return b; const c = { id: 'c' + Date.now().toString(36), trade: b.trade, name: '', city: '', phone: '', site: '', set: b.set || 0, colors: b.colors, answers: {}, months: {} }; S.clients.push(c); S.cur = c.id; return c; }
function pick(accept, text, f) { const i = el('input', { type: 'file', accept, hidden: true, onchange: async () => { const x = i.files[0]; i.value = ''; if (x) try { await f(x); } catch (e) { toast('That picture could not be opened. Try a JPG or PNG.'); } } }); return el('span', {}, i, el('button', { type: 'button', cls: 'b2', text, onclick: () => i.click() })); }
function trades() {
  const b = client(), N = $('#trades'); N.replaceChildren(...TRADES.map(t => { const cv = el('canvas', { width: 228, height: 228, 'aria-hidden': 'true' }), g = cv.getContext('2d'), s = LOOK[t].sets[0]; g.fillStyle = s[4]; g.fillRect(0, 0, 228, 228); g.translate(114, 114); g.scale(80, 80); const n = { landscaper: 'can', roofer: 'house', salon: 'dryer', auto: 'car', medspa: 'jar', law: 'paper' }[t] || propNames(t)[0]; drawProp(g, t, n, .3, { a: s[3], b: s[1], p: s[3], d: s[2], w: '#FFFFFF', s: s[1] }); return el('button', { type: 'button', 'aria-pressed': String(t === b.trade), onclick: () => { const c = client(); if (c.sample) { S.cur = 'sample-' + t; } else { c.trade = t; c.set = 0; } save(); [...N.children].forEach((z, i) => z.setAttribute('aria-pressed', String(TRADES[i] === t))); load(); } }, cv, el('span', { text: { barber: 'Barber', salon: 'Hair salon', restaurant: 'Restaurant', cafe: 'Cafe', bakery: 'Bakery', plumber: 'Plumbing, HVAC', roofer: 'Roofing', landscaper: 'Landscaping', auto: 'Auto repair', gym: 'Gym', dentist: 'Dentist', medspa: 'Med spa', groomer: 'Pet groomer', law: 'Law office' }[t] })); }));
  const on = N.querySelector('[aria-pressed="true"]'); if (on) N.scrollLeft = Math.max(0, on.offsetLeft - N.offsetLeft - 16 - 92);
}

/* ---- one post ---- */
let cur = null, fmt = 'feed', playing = 0, raf = 0, busy = false;
const dlg = $('#post'); dlg.addEventListener('close', () => { cancelAnimationFrame(raf); playing = 0; cur = null; if (!busy) paint(); }); dlg.addEventListener('cancel', e => { if (busy) e.preventDefault(); });
function open(id) { cur = id; if (!dlg.open) dlg.showModal(); editor(true); dlg.scrollTop = 0; }
const now = () => posts.find(p => p.id === cur);
function change(f) { f(edit(now())); save(); build(); editor(); }
function play(on) { cancelAnimationFrame(raf); playing = on ? performance.now() : 0; const cv = dlg.querySelector('.fr canvas'), b = $('#playB'); if (b) { b.replaceChildren(icon(on ? PAUSE : PLAY)); b.setAttribute('aria-label', on ? 'Stop the clip' : 'Play the clip'); } if (!cv) return; if (!on) { draw(cv, now(), fmt, null, cv.width); return; } const step = t => { if (!playing || !cv.isConnected) return; draw(cv, now(), fmt, (Math.max(0, t - playing) / LEN) % 1, cv.width); raf = requestAnimationFrame(step); }; raf = requestAnimationFrame(step); }
function editor(fresh) {
  const p = now(), b = client(), i = posts.indexOf(p), W = FORMATS[fmt], was = playing; if (!p) { dlg.close(); return; }
  const cv = el('canvas', { role: 'img', 'aria-label': 'The post: ' + C.plain(p.h) }); draw(cv, p, fmt, null, fmt === 'google' ? 1000 : 810); cv.style.aspectRatio = W[0] + '/' + W[1];
  const cyc = (list, v) => list[(list.indexOf(v) + 1) % list.length], cap = C.caption(p, pack, b, fmt === 'google' ? 'google' : 'social'), hasPhoto = photos.has(pkey(p));
  const go = d => { const q = posts[i + d]; if (q) { cur = q.id; editor(true); dlg.scrollTop = 0; } };
  const names = [...(p.hol ? [HOLIDAY_ART[p.hol]] : []), ...propNames(b.trade)], Ls = p.li ? ['list', ...Object.keys(LAYOUTS)] : [...new Set([defaultLook(posts[i], i, b).layout, ...Object.keys(LAYOUTS)])];
  dlg.replaceChildren(
    el('div', { cls: 'dh' }, el('h2', { id: 'pH' }, C.plain(p.h), el('small', { text: `${C.dayName(p.date)}, ${C.nice(p.time)} · ${p.holName || KIND[p.k]}` })), el('button', { type: 'button', cls: 'ico', 'aria-label': 'Post before', disabled: !i, onclick: () => go(-1) }, icon('M15 5l-7 7 7 7')), el('button', { type: 'button', cls: 'ico', 'aria-label': 'Post after', disabled: i === posts.length - 1, onclick: () => go(1) }, icon('M9 5l7 7-7 7')), el('button', { type: 'button', cls: 'ico', 'aria-label': 'Close', onclick: () => dlg.close() }, icon(X))),
    el('div', { cls: 'ed' },
      el('div', { cls: 'stage' }, el('div', { cls: 'fr' }, cv), el('div', { cls: 'sz' }, el('button', { type: 'button', cls: 'ico', id: 'playB', onclick: () => play(!playing) }), el('div', { cls: 'seg sm', role: 'group', 'aria-label': 'Size' }, Object.keys(FORMATS).map(k => el('button', { type: 'button', 'aria-pressed': String(k === fmt), text: { feed: 'Feed', story: 'Story', square: 'Square', google: 'Google' }[k], onclick: () => { fmt = k; editor(); } }))))),
      el('div', { style: 'display:grid;gap:16px;align-content:start' }, ...[
        C.waiting(p, b) ? el('div', { cls: 'note' }, el('span', { text: 'Ask the client first: ' + p.ask }), yn(p.ask, (b.answers || {})[p.ask], () => editor())) : null,
        el('div', { cls: 'row' }, el('button', { type: 'button', cls: 'b2', text: 'Other words', onclick: swap }), el('button', { type: 'button', cls: 'b2', text: 'Other layout', onclick: () => change(e => { e.look = { ...e.look, layout: cyc(Ls, p.look.layout) }; }) }), el('button', { type: 'button', cls: 'b2', text: 'Other color', onclick: () => change(e => { e.look = { ...e.look, surf: cyc(['main', 'bg', 'soft', 'ink'], p.look.surf) }; }) }), el('button', { type: 'button', cls: 'b2', text: 'Other drawing', onclick: () => change(e => { e.look = { ...e.look, prop: cyc(names, p.look.prop) }; }) }),
          pick('image/*', hasPhoto ? 'Change photo' : 'Use a photo', async f => { const k = pkey(p), d = await shrink(f, 1920, 'image/jpeg'); photos.set(k, await toImg(d)); await idb('readwrite', s => s.put(d, k)); editor(); dlg.scrollTop = 0; }), hasPhoto ? el('button', { type: 'button', cls: 'b2', text: 'Remove photo', onclick: () => { photos.delete(pkey(p)); idb('readwrite', s => s.delete(pkey(p))); editor(); } }) : null),
        el('div', { cls: 'acts' }, el('button', { type: 'button', cls: 'go', text: 'Save the picture', onclick: () => savePic(p) }), el('button', { type: 'button', cls: 'b2', id: 'clipB', text: 'Save the clip', onclick: () => saveClip(p) }), el('button', { type: 'button', cls: 'b2', text: 'Copy the caption', onclick: () => copy(dlg.querySelector('textarea').value) }), el('button', { type: 'button', cls: 'b2', 'aria-pressed': String(p.ok), text: p.ok ? 'Yes from client ✓' : 'Client said yes', onclick: () => change(e => { e.ok = !p.ok; }) }), el('button', { type: 'button', cls: 'b2', 'aria-pressed': String(p.posted), text: p.posted ? 'Posted ✓' : 'I posted it', onclick: () => change(e => { e.posted = !p.posted; }) })),
        p.shot && !hasPhoto ? el('p', { cls: 'tip', text: 'A real photo beats the drawing here: ' + p.shot + '.' }) : null,
        el('label', {}, 'Words on the picture', el('input', { type: 'text', maxlength: 70, value: p.h, onchange: e => change(x => { x.h = e.target.value.trim() || undefined; }) }), el('span', { cls: 'tip', style: 'font-weight:500', text: 'Put *stars* around the word that stands out.' })),
        el('label', {}, el('span', { cls: 'hd' }, fmt === 'google' ? 'Text for Google' : 'Caption', el('span', { cls: 'tip', id: 'cc', style: 'font-weight:500', text: cap.length + ' characters' })), el('textarea', { readonly: fmt === 'google', oninput: e => { $('#cc').textContent = e.target.value.length + ' characters'; }, onchange: e => { edit(p).cap = e.target.value.trim() || undefined; save(); build(); } }, cap)),
        slideCount(p) ? el('div', {}, el('p', { cls: 'tip', text: 'This checklist is also a swipe post, one point per slide.' }), el('div', { cls: 'slides' }, Array.from({ length: slideCount(p) }, (_, k) => { const s = el('canvas', { role: 'img', 'aria-label': 'Slide ' + (k + 1) }); drawSlide(s, p, k); return s; })), el('button', { type: 'button', cls: 'b2', style: 'width:100%', text: 'Save the ' + slideCount(p) + ' slides', onclick: () => saveSlides(p) })) : null,
        pack.note ? el('p', { cls: 'tip', text: pack.note }) : null,].filter(Boolean))));
  play(!!was || (fresh && !calm.matches));
}
function swap() { const p = now(), b = client(); if (p.hol) { const q = (pack.holiday || {})[p.hol] || [], a = [...q, ...common.holiday[p.hol]], j = a.findIndex(x => C.fill({ date: p.date, h: x[0], b: x[1] }, pack, common, b, 0).h === p.h), x = a[(j + 1) % a.length]; if (a.length < 2) { toast('There is one line for this day. Type your own below.'); return; } change(e => { e.x = { h: x[0], b: x[1] }; delete e.h; delete e.cap; }); return; }
  const O = C.options(pack, common, b, ym, p.k), here = new Set(posts.map(q => q.h)), f = x => C.fill({ date: p.date, h: x.h, b: x.b }, pack, common, b, 0).h, j = O.findIndex(x => f(x) === p.h); for (let n = 1; n <= O.length; n++) { const x = O[(j + n) % O.length]; if (!here.has(f(x))) { change(e => { e.x = { k: x.k, h: x.h, b: x.b || '', li: x.li, ask: x.ask, shot: x.shot }; delete e.h; delete e.cap; }); return; } } toast('Every line of this kind is already in the month.'); }
async function copy(t) { try { await navigator.clipboard.writeText(t); toast('Caption copied.'); } catch (e) { const a = dlg.querySelector('textarea'); if (a) { a.focus(); a.select(); try { document.execCommand('copy'); toast('Caption copied.'); return; } catch (x) { /* */ } } toast('Press and hold the text to copy it.'); } }

/* ---- files ---- */
const blobOf = (cv, q = .92) => new Promise((r, x) => cv.toBlob(b => b ? r(b) : x(Error('no picture')), 'image/jpeg', q));
function down(blob, name) { const u = URL.createObjectURL(blob), a = el('a', { href: u, download: name }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 6e4); }
/* on a phone the share sheet is the way into Photos; on a computer it is a plain download */
async function give(blob, name) { const f = new File([blob], name, { type: blob.type }); if (matchMedia('(pointer: coarse)').matches && navigator.canShare && navigator.canShare({ files: [f] })) { try { await navigator.share({ files: [f] }); return; } catch (e) { if (e.name === 'AbortError') return; } } down(blob, name); toast('Saved to your downloads.'); }
const pre = () => (client().sample ? 'SAMPLE_' : '') + (slug(client().name) || 'client');
async function savePic(p) { const cv = document.createElement('canvas'); draw(cv, p, fmt); await give(await blobOf(cv), `${pre()}_${C.fileBase(p, posts.findIndex(q => q.id === p.id))}_${fmt}.jpg`); }
async function saveSlides(p) { const F = [], cv = document.createElement('canvas'); for (let k = 0; k < slideCount(p); k++) { drawSlide(cv, p, k); F.push(new File([await blobOf(cv)], `${pre()}_${p.date}_slide${k + 1}.jpg`, { type: 'image/jpeg' })); } if (matchMedia('(pointer: coarse)').matches && navigator.canShare && navigator.canShare({ files: F })) { try { await navigator.share({ files: F }); return; } catch (e) { if (e.name === 'AbortError') return; } } const D = []; for (const f of F) D.push({ name: f.name, data: new Uint8Array(await f.arrayBuffer()) }); down(new Blob(C.zip(D), { type: 'application/zip' }), `${pre()}_${p.date}_slides.zip`); toast('Slides saved to your downloads.'); }
const mime = () => ['video/mp4;codecs=avc1.42E01E', 'video/mp4', 'video/webm;codecs=vp9', 'video/webm'].find(t => window.MediaRecorder && MediaRecorder.isTypeSupported(t));
/* record a canvas in real time: paint(ctx canvas, 0..1) for `ms` milliseconds */
async function film(paintAt, ms, tick) {
  const type = mime(); if (!type || !HTMLCanvasElement.prototype.captureStream) throw Error('This browser cannot record clips. Safari on the phone or Chrome can.'); const cv = document.createElement('canvas'); paintAt(cv, 0); const st = cv.captureStream(30), rec = new MediaRecorder(st, { mimeType: type, videoBitsPerSecond: 8e6 }), parts = []; rec.ondataavailable = e => e.data.size && parts.push(e.data); const done = new Promise((r, x) => { rec.onstop = r; rec.onerror = () => x(Error('The recording stopped. Try again.')); }), hid = () => { gone = true; }; let gone = document.hidden; document.addEventListener('visibilitychange', hid);
  rec.start(); const t0 = performance.now(); await new Promise(r => { const step = t => { const T = (t - t0) / ms; if (T >= 1 || stop || gone) { r(); return; } paintAt(cv, Math.max(0, T)); tick && tick(T); requestAnimationFrame(step); }; requestAnimationFrame(step); }); rec.stop(); await done; st.getTracks().forEach(t => t.stop()); document.removeEventListener('visibilitychange', hid); if (gone) throw Error('Keep this page open while it records. Try again.'); return new Blob(parts, { type: type.split(';')[0] });
}
export const clip = (p, f, tick) => film((cv, T) => draw(cv, p, f, T), LEN, tick);
const scenes = () => reelScenes(posts, client(), pack);
function drawReel(cv, sc, T, w = 1080) { if (cv.width !== w) { cv.width = w; cv.height = w * 16 / 9; } const g = cv.getContext('2d'); g.setTransform(w / 1080, 0, 0, w / 1080, 0, 0); if (T == null) render(g, 1080, 1920, sc[0], client(), null, { logo }); else renderReel(g, 1080, 1920, sc, client(), T, { logo }); }
export const reel = tick => { const sc = scenes(); return film((cv, T) => drawReel(cv, sc, T), reelMs(sc), tick); };
function drawSlide(cv, p, i) { cv.width = 1080; cv.height = 1350; renderSlide(cv.getContext('2d'), 1080, 1350, p, client(), i, { logo }); }
const ext = b => b.type === 'video/mp4' ? 'mp4' : 'webm';
let reelRaf = 0, reelMade = null;
function reelCard() {
  cancelAnimationFrame(reelRaf); const box = $('#reel'), sc = scenes(); if (!sc) { box.hidden = true; return; } box.hidden = false; const cv = el('canvas', { role: 'img', 'aria-label': 'The reel: ' + sc.map(x => C.plain(x.h)).join('. ') }); drawReel(cv, sc, null, 540); let t0 = 0;
  const pb = el('button', { type: 'button', cls: 'b2', onclick: () => { t0 = t0 ? 0 : performance.now(); lab(); cancelAnimationFrame(reelRaf); if (!t0) { drawReel(cv, sc, null, 540); return; } const step = t => { if (!t0 || !cv.isConnected) return; drawReel(cv, sc, Math.max(0, t - t0) / reelMs(sc) % 1, 540); reelRaf = requestAnimationFrame(step); }; reelRaf = requestAnimationFrame(step); } }), lab = () => pb.replaceChildren(icon(t0 ? PAUSE : PLAY), t0 ? 'Stop' : 'Play'); lab(); reelMade = null;
  const sv = el('button', { type: 'button', cls: 'b2', text: 'Save the reel', onclick: async () => { if (busy) return; const nm = b => `${pre()}_${ym}_reel.${ext(b)}`; if (reelMade) { await give(reelMade, nm(reelMade)); return; } busy = true; stop = false; if (t0) pb.click(); try { const b = await reel(T => { sv.textContent = 'Recording ' + Math.round(T * 100) + '%'; }); if (matchMedia('(pointer: coarse)').matches) { reelMade = b; sv.textContent = 'Ready: save it'; toast('Reel ready. Tap once more to save it.'); } else { sv.textContent = 'Save the reel'; await give(b, nm(b)); } } catch (e) { sv.textContent = 'Save the reel'; toast(e.message); } busy = false; } });
  box.replaceChildren(cv, el('div', {}, el('h2', { text: 'The reel' }), el('p', { cls: 'mut', text: `${Math.round(reelMs(sc) / 1000)} seconds from this month's tips. No sound: add a song in Instagram.` }), el('div', { cls: 'row' }, pb, sv, el('button', { type: 'button', cls: 'b2', text: 'Copy its caption', onclick: () => copy(C.reelCaption(sc, posts, pack, client())) }))));
}
let made = null;
async function saveClip(p) {
  if (busy) return; stop = false; const id = p.id + fmt + JSON.stringify(p.look) + p.h + photos.has(pkey(p)); if (made && made.id === id) { await give(made.blob, made.name); return; }
  const on = playing; play(false); busy = true; const btn = () => $('#clipB');
  try { const b = await clip(p, fmt, T => { if (btn()) btn().textContent = 'Recording ' + Math.round(T * 100) + '%'; }); const mp4 = b.type === 'video/mp4', name = `${pre()}_${C.fileBase(p, posts.findIndex(q => q.id === p.id))}_${fmt}.${mp4 ? 'mp4' : 'webm'}`; made = { id, blob: b, name }; busy = false;
    if (matchMedia('(pointer: coarse)').matches) { btn().textContent = 'Ready: save it'; toast('Clip ready. Tap once more to save it.'); } else { btn().textContent = 'Save the clip'; await give(b, name); if (!mp4) toast('Saved as WebM. Instagram wants MP4: make it in Safari on the phone.'); }
  } catch (e) { busy = false; if (btn()) btn().textContent = 'Save the clip'; toast(e.message); } if (on && dlg.open) play(true);
}

/* ---- the pack ---- */
const pk = $('#pack'); let stop = false; pk.addEventListener('cancel', e => { if (busy) { e.preventDefault(); stop = true; } });
function packDialog() {
  const w = posts.filter(p => C.waiting(p, client())).length, ck = (id, t, s, on, dis) => el('label', { cls: 'ck' }, el('input', { type: 'checkbox', id, checked: on, disabled: dis }), el('span', {}, t, el('small', { text: s })));
  pk.replaceChildren(el('div', { cls: 'dh' }, el('h2', { id: 'kH' }, 'Get the pack', el('small', { text: `${client().name || 'Client'}, ${$('#mon').textContent}` })), el('button', { type: 'button', cls: 'ico', 'aria-label': 'Close', onclick: () => { if (busy) stop = true; else pk.close(); } }, icon(X))),
    el('div', { cls: 'pk' }, w ? el('p', { cls: 'note', text: `${w} post${w === 1 ? '' : 's'} still need${w === 1 ? 's' : ''} a yes from the client. They go in a folder called "ask first".` }) : null, client().sample ? el('p', { cls: 'tip', text: 'This is the sample business. The files are marked SAMPLE.' }) : null,
      el('div', {}, ck('f-feed', 'Feed pictures', '1080 x 1350, for Instagram and Facebook', true), ck('f-story', 'Story pictures', '1080 x 1920', true), ck('f-square', 'Square pictures', '1080 x 1080', false), ck('f-google', 'Google pictures', '1200 x 900, for the Google Business page', false), ck('f-clips', 'Reel and clips', mime() ? `The reel and ${posts.length} moving stories. Records for about ${Math.ceil((posts.length * LEN + 15000) / 60000)} minutes, keep the page open` : 'This browser cannot record. Use Safari on the phone or Chrome', false, !mime())),
      el('p', { cls: 'tip', text: 'Always inside: every caption, a schedule for Excel, a calendar file that reminds you, swipe slides, one preview picture and the message for the client.' }),
      el('progress', { id: 'prog', max: 1, value: 0, hidden: true, 'aria-label': 'Making the pack' }), el('button', { type: 'button', cls: 'go', id: 'make', text: 'Make the pack', onclick: makePack }), el('div', { cls: 'row' }, el('button', { type: 'button', cls: 'b2', text: 'Send the client a preview', onclick: async () => { await give(await blobOf(preview()), pre() + '_' + ym + '_preview.jpg'); } }), el('button', { type: 'button', cls: 'b2', text: 'Copy the client message', onclick: async () => { try { await navigator.clipboard.writeText(C.clientMessage(posts, pack, client(), ym)); toast('Message copied. You send it yourself.'); } catch (e) { toast('Copy is blocked here. The message is inside the pack.'); } } })), el('div', { cls: 'win' }, el('h3', { text: 'Not a client yet?' }), el('p', { cls: 'tip', text: client().sample ? 'Type the shop\'s name in Client details first. Then this makes three posts with their name on them, a gift that opens the door.' : `Three finished posts for ${client().name || 'this shop'} in one picture, a gift that opens the door. You send it yourself.` }), el('div', { cls: 'row' }, el('button', { type: 'button', cls: 'b2', text: 'Save 3 free samples', disabled: client().sample, onclick: async () => { await give(await blobOf(strip()), pre() + '_3_samples.jpg'); } }), el('button', { type: 'button', cls: 'b2', text: 'Copy the text for it', disabled: client().sample, onclick: async () => { try { await navigator.clipboard.writeText(C.samplerMessage(client())); toast('Text copied. You send it yourself.'); } catch (e) { toast('Copy is blocked in this browser.'); } } }))))); pk.showModal();
}
function strip() { const P = C.sampler(posts, client()), w = 1080, h = 1350, g = 40, cv = document.createElement('canvas'); cv.width = P.length * w + (P.length + 1) * g; cv.height = h + g * 2; const c = cv.getContext('2d'); c.fillStyle = '#FFFFFF'; c.fillRect(0, 0, cv.width, cv.height); P.forEach((p, i) => { const t = document.createElement('canvas'); draw(t, p, 'feed'); c.drawImage(t, g + i * (w + g), g); }); return cv; }
function preview() { const cols = 3, w = 480, h = 600, g = 12, cv = document.createElement('canvas'), top = 150, rows = Math.ceil(posts.length / cols), pal = palette(client()); cv.width = cols * w + (cols + 1) * g; cv.height = top + rows * (h + 56) + g; const c = cv.getContext('2d'); c.fillStyle = '#FFFFFF'; c.fillRect(0, 0, cv.width, cv.height); c.fillStyle = pal.ink; c.font = '800 52px Manrope, sans-serif'; c.fillText((client().name || 'Your posts'), g + 12, 76); c.font = '500 30px Manrope, sans-serif'; c.fillText($('#mon').textContent + (client().sample ? ' · sample' : ''), g + 12, 120);
  posts.forEach((p, i) => { const t = document.createElement('canvas'); draw(t, p, 'feed', null, w); const x = g + (i % cols) * (w + g), y = top + Math.floor(i / cols) * (h + 56); c.drawImage(t, x, y); c.fillStyle = pal.ink; c.font = '700 24px Manrope, sans-serif'; c.fillText(`${i + 1}. ${C.dayName(p.date)}`, x + 4, y + h + 32); }); return cv; }
export async function makeFiles(kinds, tick = () => {}, clips = false) {
  const b = client(), F = [], add = async (name, x) => F.push({ name, data: typeof x === 'string' ? x : new Uint8Array(await x.arrayBuffer()) }), cv = document.createElement('canvas'), tot = kinds.length * posts.length || 1; let n = 0;
  for (const k of kinds) for (let i = 0; i < posts.length; i++) { if (stop) return null; const p = posts[i]; draw(cv, p, k); await add(`${C.waiting(p, b) ? 'ask first/' : ''}${k}/${C.fileBase(p, i)}.jpg`, await blobOf(cv)); tick(++n / tot); await new Promise(r => setTimeout(r)); }
  for (let i = 0; i < posts.length; i++) for (let k = 0; k < slideCount(posts[i]); k++) { drawSlide(cv, posts[i], k); await add(`${C.waiting(posts[i], b) ? 'ask first/' : ''}swipe/${C.fileBase(posts[i], i)}_slide${k + 1}.jpg`, await blobOf(cv)); }
  if (clips) { const sc = scenes(), all = posts.length * LEN + (sc ? reelMs(sc) : 0); let at = 0; const say = (T, ms) => tick((at + T * ms) / all, 'Recording'); if (sc) { const v = await reel(T => say(T, reelMs(sc))); if (stop) return null; await add('reel.' + ext(v), v); await add('reel_caption.txt', '\ufeff' + C.reelCaption(sc, posts, pack, b)); at += reelMs(sc); } for (let i = 0; i < posts.length; i++) { const v = await clip(posts[i], 'story', T => say(T, LEN)); if (stop) return null; await add(`${C.waiting(posts[i], b) ? 'ask first/' : ''}clips/${C.fileBase(posts[i], i)}.${ext(v)}`, v); at += LEN; } }
  const txt = w => posts.map((p, i) => `${i + 1}. ${C.dayName(p.date, true)}, ${C.nice(p.time)}${C.waiting(p, b) ? '\nASK THE CLIENT FIRST: ' + p.ask : ''}\n\n${C.caption(p, pack, b, w)}\n`).join('\n----------------------------------------\n\n');
  await add('preview.jpg', await blobOf(preview())); await add('captions.txt', '\ufeff' + txt('social')); await add('captions_google.txt', '\ufeff' + txt('google')); await add('schedule.csv', C.csv(posts, pack, b)); await add('calendar.ics', C.ics(posts, pack, b)); await add('message_to_client.txt', '\ufeff' + C.clientMessage(posts, pack, b, ym)); await add('HOW_TO_POST.txt', howTo()); return F;
}
const howTo = () => ['1. Send preview.jpg and the text in message_to_client.txt to the client. Wait for the yes.', '2. Open Meta Business Suite, Planner. For each post: add the picture from "feed", paste the caption, set the date and time from schedule.csv. Do the same with "story".', '3. Google Business page: use captions_google.txt. It has no phone number and no hashtags, Google turns those away. Use the Call button instead.', '', 'Posting times are a sensible start for this trade, not a measured result. After a month, look at what got the most reach and move the times.', 'All drawings were made for this pack by code: no stock photos and nothing to license. Fonts: SIL Open Font License.', pack.note || ''].join('\r\n');
async function makePack() {
  if (busy) return; const ks = Object.keys(FORMATS).filter(k => $('#f-' + k).checked), bar = $('#prog'), btn = $('#make'); busy = true; stop = false; bar.hidden = false; btn.disabled = true; btn.textContent = 'Drawing...';
  try { const F = await makeFiles(ks, (v, s) => { bar.value = v; if (s) btn.textContent = s + ' ' + Math.round(v * 100) + '%'; }, $('#f-clips').checked); if (F) { const z = new Blob(C.zip(F), { type: 'application/zip' }); down(z, `${pre()}_${ym}_posts.zip`); toast(`Pack saved: ${F.length} files, ${(z.size / 1048576).toFixed(1)} MB.`); } } catch (e) { toast('The pack did not finish: ' + e.message); } busy = false; const was = stop; stop = false; bar.hidden = true; btn.disabled = false; btn.textContent = 'Make the pack'; if (was) pk.close();
}

$('#get').onclick = packDialog; const mv = d => { ym = C.shift(ym, d); S.ym = ym; save(); load(); }; $('#prev').onclick = () => mv(-1); $('#next').onclick = () => mv(1);
document.querySelectorAll('[data-view]').forEach(b => b.onclick = () => { S.view = b.dataset.view; save(); paint(); });
let rw = innerWidth; addEventListener('resize', () => { if (Math.abs(innerWidth - rw) > 80) { rw = innerWidth; if (posts.length && !dlg.open) paint(); } });
{ const t = new URLSearchParams(location.search).get('trade'); if (LOOK[t]) S.cur = 'sample-' + t; }
/* another agency page may hand a business over: social/index.html?trade=roofer&name=...&city=...&phone=...&site=... (stays in this browser) */
{ const q = new URLSearchParams(location.search), nm = (q.get('name') || '').trim().slice(0, 80); if (nm) { let c = S.clients.find(x => !x.sample && x.name.toLowerCase() === nm.toLowerCase()); if (!c) { c = { id: 'c' + Date.now().toString(36), trade: LOOK[q.get('trade')] ? q.get('trade') : 'barber', name: nm, city: (q.get('city') || '').slice(0, 60), phone: (q.get('phone') || '').slice(0, 30), site: (q.get('site') || '').replace(/^https?:\/\//, '').replace(/\/$/, '').slice(0, 80), set: 0, answers: {}, months: {} }; S.clients.push(c); } S.cur = c.id; save(); history.replaceState(null, '', location.pathname); } }
trades(); load().then(() => { window.__ready = true; });
window.__social = { files: makeFiles, zip: C.zip, posts: () => posts, clip, reel };

/* one client, every tool (../oneclient.js, agency captain 12-26) */
import { offer } from '../oneclient.js?v=1';
const TRADE_OF = [[/barber/i, 'barber'], [/hair|salon/i, 'salon'], [/cafe|coffee/i, 'cafe'], [/restaurant|diner|pizza/i, 'restaurant'], [/baker|cake/i, 'bakery'], [/plumb|hvac|heat|cool|air cond/i, 'plumber'], [/roof/i, 'roofer'], [/landscap|lawn|garden|tree/i, 'landscaper'],
  [/auto|\bcar\b|mechanic|detail/i, 'auto'], [/gym|fitness|yoga/i, 'gym'], [/dent/i, 'dentist'], [/\bspa\b|medspa|aesthet|skin/i, 'medspa'], [/groom|pet|dog/i, 'groomer'], [/\blaw|attorney/i, 'law']];
offer('social', (j) => {
  let c = S.clients.find((x) => !x.sample && x.name === j.name);
  if (!c) {
    const k = TRADE_OF.find((x) => x[0].test(String(j.trade || '')));
    if (!k) { toast('No posts written for this trade yet. Pick the closest one below.'); return; }   // never another trade's posts under their name
    c = { id: 'c' + Date.now().toString(36), trade: k[1], name: String(j.name).slice(0, 60), city: [j.town, j.state].filter(Boolean).join(', '), phone: String(j.phone || ''), site: String(j.domain || ''), set: 0, answers: {}, months: {} };
    S.clients.push(c);
  }
  S.cur = c.id; save(); trades(); load();
});
