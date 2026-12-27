// The Agency tab (renaissance/agency.html): the nightly agency bot's REAL numbers from ./agency_bot.json (agency/bot.py writes it:
// counts, $ totals, offers, next steps, top leads by business name only). Text only: every value goes in through textContent, never
// as markup; a link is made only from an https address. The owner's Approve / Skip taps stay in this browser ('agency.bot.v1') until
// "Export my decisions" hands them to `python -m agency.bot import <file>` on the PC. No other network call, nothing is sent from here.
import * as C from './agencybotcore.js?v=1';

const $ = (id) => document.getElementById(id);
let MODEL = null;
const SHOW = { queue: 3, top: 3, calls: 3 };          // long lists start short (phone first; design wave 12-22: 3 each); 'Show all' opens them
const OPEN = { queue: false, top: false, calls: false };
const EXPORTED = 'agency.bot.exported';     // when he last exported, on this phone only (the "Ready to send" list)

function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') e.className = v;
    else if (k === 'text') e.textContent = v;
    else e.setAttribute(k, v === true ? '' : String(v));
  }
  for (const k of kids.flat()) {
    if (k == null || k === false) continue;
    e.append(k instanceof Node ? k : document.createTextNode(String(k)));
  }
  return e;
}
const setText = (id, t) => { const e = $(id); if (e) e.textContent = t; };

function readStore() {
  try { return C.parseStore(localStorage.getItem(C.STORE_KEY)); } catch (_) { return C.parseStore(null); }
}
function writeStore(st) {
  try { localStorage.setItem(C.STORE_KEY, JSON.stringify(st)); return true; } catch (_) { return false; }
}

async function load() {
  const ac = typeof AbortController === 'function' ? new AbortController() : null;
  const timer = ac ? setTimeout(() => ac.abort(), 12000) : 0;
  try {
    const r = await fetch('./agency_bot.json', { cache: 'no-cache', ...(ac ? { signal: ac.signal } : {}) });
    return r.ok ? await r.json() : null;
  } catch (_) {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

// ---------------------------------------------------------------------------------------------- the street (hero)
// The picture and its loop are the last frame of the film tools/films/intros/street.py: street lamps only, every window dark. GLOW = the
// light each of the 30 windows adds, cut out of real renders (street_hero.py glow): [x, y, w, h in the sheet, x, y in the 1080 px wide
// picture]; the sheet is stored at 3/4 size. One lead decided = one window. The canvas paints only while a window changes.
const GLOW = [
  [0, 4134, 908, 1044, 72, 452], [0, 1630, 972, 1252, 0, 448], [170, 6186, 484, 768, 208, 560], [0, 6988, 552, 728, 208, 624],
  [0, 6186, 168, 800, 396, 484], [656, 6186, 176, 740, 428, 532], [910, 4134, 120, 1016, 200, 208], [766, 2884, 124, 1084, 264, 168],
  [456, 2884, 104, 1148, 336, 120], [936, 5180, 140, 804, 364, 444], [554, 6988, 108, 720, 168, 252], [664, 6988, 104, 428, 344, 384],
  [770, 6988, 108, 284, 348, 428], [0, 0, 220, 1628, 796, 292], [432, 0, 180, 1456, 0, 520], [774, 5180, 160, 928, 512, 428],
  [974, 1630, 92, 1252, 260, 104], [438, 5180, 192, 944, 592, 464], [222, 0, 208, 1572, 720, 300], [562, 2884, 92, 1148, 228, 148],
  [312, 5180, 124, 968, 432, 368], [880, 6988, 172, 208, 28, 312], [210, 5180, 100, 980, 172, 180], [194, 2884, 80, 1168, 352, 64],
  [0, 5180, 208, 1004, 636, 492], [0, 2884, 192, 1248, 84, 544], [656, 2884, 108, 1136, 396, 220], [632, 5180, 140, 940, 484, 400],
  [366, 2884, 88, 1152, 200, 148], [276, 2884, 88, 1168, 300, 108],
];
// From 700 px up the same street is drawn again for the wide shape (tools/films/intros/street_wide.py, agency-wide.css), with its own lights.
const GLOW_WIDE = [
  [1264, 0, 232, 576, 1004, 240], [312, 836, 180, 553, 624, 280], [748, 836, 132, 484, 932, 216], [968, 836, 124, 460, 980, 244], [640, 836, 104, 488, 896, 192], [1096, 836, 96, 452, 920, 216],
  [1092, 0, 92, 608, 788, 80], [1000, 0, 88, 620, 828, 64], [828, 0, 72, 640, 868, 44], [884, 836, 80, 480, 888, 188], [496, 836, 72, 536, 772, 100], [1484, 836, 56, 184, 880, 164],
  [308, 1416, 52, 48, 880, 184], [0, 1416, 184, 172, 1104, 0], [1196, 836, 284, 280, 1248, 108], [184, 836, 124, 564, 936, 136], [572, 836, 64, 512, 828, 32], [484, 0, 140, 676, 984, 136],
  [0, 0, 184, 829, 1048, 4], [1188, 0, 72, 588, 808, 48], [1500, 0, 104, 576, 896, 124], [188, 1416, 116, 140, 632, 20], [0, 836, 72, 576, 776, 64], [628, 0, 60, 672, 880, 16],
  [188, 0, 140, 693, 1012, 140], [332, 0, 148, 693, 636, 140], [904, 0, 92, 640, 884, 56], [76, 836, 104, 572, 924, 132], [764, 0, 60, 648, 796, 48], [692, 0, 68, 652, 848, 36],
];
const TALL = { w: 1080, h: 2348, glow: GLOW, still: 'assets/hs-agency-street.webp?v=3', loop: 'assets/hs-agency-street.mp4?v=2', light: 'assets/hs-agency-glow.webp?v=2' };
const WIDE = { w: 1600, h: 833, glow: GLOW_WIDE, still: 'assets/hs-agency-wide.webp?v=1', loop: 'assets/hs-agency-wide.mp4?v=1', light: 'assets/hs-agency-wide-glow.webp?v=1' };
const BIG = window.matchMedia('(min-width: 700px)');
const STREET = { pic: TALL, at: [0.5, 0], img: null, lv: GLOW.map(() => 0), age: GLOW.map(() => 0), want: -1, c: null, x: null, w: 0, h: 0, raf: 0, last: 0 };
function flick(k) { return k >= 1 ? 1 : k < 0.14 ? 0.55 : k < 0.3 ? 0.08 : k < 0.46 ? 0.8 : k < 0.6 ? 0.3 : 0.3 + 0.7 * (k - 0.6) / 0.4; }   // a shop's tubes coming on
function paintStreet() {
  const S = STREET, x = S.x;
  if (!S.img || !S.w) return;
  const P = S.pic, k = Math.max(S.w / P.w, S.h / P.h), ox = (S.w - P.w * k) * S.at[0], oy = (S.h - P.h * k) * S.at[1];
  x.globalCompositeOperation = 'source-over';
  x.clearRect(0, 0, S.w, S.h);
  x.globalCompositeOperation = 'screen';
  P.glow.forEach((g, i) => {
    if (S.lv[i] <= 0) return;
    x.globalAlpha = S.lv[i];
    x.drawImage(S.img, g[0] * 0.75, g[1] * 0.75, g[2] * 0.75, g[3] * 0.75, ox + g[4] * k, oy + g[5] * k, g[2] * k, g[3] * k);
  });
  x.globalAlpha = 1;
}
function stepStreet(n) {
  const S = STREET, dt = Math.min(0.05, (n - S.last) / 1000 || 0);
  S.last = n;
  S.raf = 0;
  if (window.HS.held()) { S.raf = requestAnimationFrame(stepStreet); return; }      // the film first
  let moving = false;
  for (let i = 0; i < GLOW.length; i++) {
    const on = i < S.want;
    if (S.lv[i] === (on ? 1 : 0)) continue;
    moving = true;
    if (!on) { S.lv[i] = Math.max(0, S.lv[i] - dt / 0.3); S.age[i] = 0; continue; }
    if (i && S.age[i - 1] < 0.09 && S.lv[i - 1] < 1) break;                         // several at once: up the street, one after another
    S.age[i] += dt;
    S.lv[i] = i ? Math.min(1, S.age[i] / 0.32) : flick(S.age[i] / 0.6);
  }
  paintStreet();
  if (moving) S.raf = requestAnimationFrame(stepStreet);
}
function startStreet() {
  const box = $('ab-view'), S = STREET;
  if (!window.HS) return;
  const P = S.pic = BIG.matches ? WIDE : TALL;
  box.textContent = '';                                      // a window dragged across 700 px, an iPad turned: the other picture
  window.HS.view(box, { still: P.still, loop: P.loop });
  S.c = h('canvas', { 'aria-hidden': 'true' });
  S.x = S.c.getContext('2d');
  box.append(S.c);
  const size = () => {
    const d = Math.min(3, window.devicePixelRatio || 1);      // a phone's own sharpness; it only draws while a light comes on
    const pos = getComputedStyle(box.firstChild).objectPosition.split(' ').map((v) => parseFloat(v) / 100);   // the lights sit where the css puts the picture
    if (pos.length === 2 && pos.every(isFinite)) S.at = pos;
    S.w = box.clientWidth; S.h = box.clientHeight;
    S.c.width = Math.round(S.w * d); S.c.height = Math.round(S.h * d);
    S.x.setTransform(d, 0, 0, d, 0, 0);
    paintStreet();
  };
  size();
  if (S.ro) S.ro.disconnect();
  if (typeof ResizeObserver === 'function') { S.ro = new ResizeObserver(size); S.ro.observe(box); }
  if (!S.live) { S.live = true; BIG.addEventListener('change', startStreet); }
  const im = new Image();
  S.img = null;
  im.onload = () => { if (S.pic === P) { S.img = im; paintStreet(); } };
  im.src = P.light;
}
function lightStreet(decided, total) {
  const S = STREET, first = S.want < 0;
  S.want = Math.min(GLOW.length, total <= GLOW.length ? decided : Math.ceil(decided * GLOW.length / total));
  if (!S.c) return;
  if (first || window.HS.calm) { S.lv = GLOW.map((g, i) => (i < S.want ? 1 : 0)); paintStreet(); return; }     // what he did before is simply lit
  if (!S.raf) { S.last = performance.now(); S.raf = requestAnimationFrame(stepStreet); }
}

/** the road to the first client: where he is now. Pick until the first yes, show until a call is logged, call until someone says yes, then close */
function renderRoad(m) {
  const st = readStore(), yes = m.ok ? m.queue.filter((q) => (st.decisions[q.id] || {}).s === 'approve') : [], calls = readCalls();
  const now = yes.some((q) => calls[q.id] === 'yes') ? 'close' : yes.some((q) => calls[q.id]) ? 'call' : yes.length ? 'show' : 'pick';
  const of = m.ok && m.offers.find((o) => o.setup && o.monthly);
  setText('road-h', m.ok && m.money.clients ? 'Your next client' : 'Your first client');
  setText('road-usd', of ? C.money(of.setup) + ' + ' + C.money(of.monthly) + ' a month' : '');
  const call = document.querySelector('#ab-road [data-step="call"]');      // his own yes list first, else the hundred best
  if (call) call.setAttribute('href', yes.length ? '#ab-ready-sec' : '../agency/leads/top100.html');
  let before = true;
  document.querySelectorAll('#ab-road [data-step]').forEach((a) => {
    const here = a.getAttribute('data-step') === now;
    if (here) before = false;
    a.classList.toggle('done', before);
    if (here) a.setAttribute('aria-current', 'step'); else a.removeAttribute('aria-current');
  });
}

function renderHero(m) {
  renderRoad(m);
  const pill = $('ab-pill');
  if (!m.ok) { setText('ab-line', 'Websites for local shops'); setText('ab-sub', 'No shops to look at yet.'); return; }
  const c = C.decisionCounts(readStore(), m.queue), n = m.queue.length, done = c.approve + c.skip;
  pill.textContent = ' \u00b7 ' + m.area.label + (m.money.clients ? ' \u00b7 ' + C.plural(m.money.clients, 'client') : '')
    + (m.status === 'stale' ? ' \u00b7 list from ' + m.madeText.split(',')[0] : '');
  setText('ab-line', !n ? 'No new shops tonight' : c.open ? C.plural(c.open, 'shop') + ' to decide' : 'Every window is lit');
  setText('ab-sub', !n ? 'The bot looks for more every night.' : !done ? 'Worth a call? Each answer lights a window.' : c.approve + ' approved, ' + c.skip + ' skipped.');
  lightStreet(done, n);
}

// ---------------------------------------------------------------------------------------------- the deck: one shop at a time
const DRAG = { id: 0, x0: 0, y0: 0, dx: 0, t0: 0, el: null, on: false };
let BUSY = false;
function openQueue(m, st) { return m.queue.filter((q) => !st.decisions[q.id]); }
function lastDecided(m, st) {
  let best = null;
  for (const q of m.queue) { const d = st.decisions[q.id]; if (d && (!best || d.t > best.t)) best = { q, t: d.t }; }
  return best ? best.q : null;
}
function card(m, q, top) {
  const of = m.offers.find((o) => o.name === q.package);
  const why = q.why.map((w) => w.replace(/^(No website|Site down|Weak site|Dated site): /, (a, b) => (b === q.siteWord ? '' : a)));
  const say = why[0] ? why[0].charAt(0).toUpperCase() + why[0].slice(1) : '';
  return h('article', { class: 'ab-card', 'data-id': q.id, 'aria-hidden': top ? null : 'true', inert: !top },
    h('p', { class: 'ab-card-k' }, h('b', { text: q.siteWord }), [q.trade, q.town].filter(Boolean).map((x) => ' \u00b7 ' + x.charAt(0).toUpperCase() + x.slice(1)).join('')),
    h('h2', { class: 'ab-card-n', text: q.name }),
    say ? h('p', { class: 'ab-card-w', text: say + '.' }) : null,
    h('p', { class: 'ab-card-p' }, (q.package || 'Package') + (of ? ' ' + C.money(of.setup) + ' + ' + C.money(of.monthly) + '/mo' : '') + ' \u00b7 ' + (q.channel === 'call' ? 'Call them' : q.channel === 'email' ? 'Email them' : 'No contact yet')),
    q.href ? h('a', { class: 'ab-web', href: q.href, rel: 'noopener noreferrer', target: '_blank', text: q.domain }) : null,
    h('span', { class: 'ab-stamp yes', 'aria-hidden': 'true', text: 'Approve' }), h('span', { class: 'ab-stamp no', 'aria-hidden': 'true', text: 'Skip' }));
}
function renderDeck(m) {
  const st = readStore(), open = openQueue(m, st), c = C.decisionCounts(st, m.queue), box = $('ab-cards');
  const top = open[0];
  $('deck-undo').disabled = !lastDecided(m, st);
  $('deck-skip').disabled = $('deck-yes').disabled = !top;
  $('ab-acts').classList.toggle('over', !top);
  $('ab-acts').hidden = !m.queue.length;
  if (top) {
    $('deck-skip').setAttribute('aria-label', 'Skip ' + top.name);
    $('deck-yes').setAttribute('aria-label', 'Approve ' + top.name);
    box.replaceChildren(...open.slice(0, 2).reverse().map((q) => card(m, q, q === top)));
  } else {
    box.replaceChildren(h('article', { class: 'ab-card end' },
      h('h2', { class: 'ab-card-n', text: m.queue.length ? 'You have been through all ' + m.queue.length : 'Nothing waiting' }),
      h('p', { class: 'ab-card-w', text: m.queue.length ? c.approve + ' approved, ' + c.skip + ' skipped. Export them so the PC has your choices.' : 'The bot adds the best new shops every night.' })));
  }
  $('deck-hint').hidden = !!top && c.approve + c.skip > 0;          // he knows how after the first one
  setText('deck-hint', top ? 'Nothing is sent. Swipe to answer.' : 'New shops arrive with the bot\u2019s next run.');
}
function lean(el, dx) {
  const k = Math.min(1, Math.abs(dx) / 96);
  el.style.transform = dx ? 'translate3d(' + dx.toFixed(1) + 'px,0,0) rotate(' + (dx * 0.035).toFixed(2) + 'deg)' : '';
  el.querySelectorAll('.ab-stamp').forEach((s) => { s.style.opacity = s.classList.contains('yes') === (dx > 0) ? k : 0; });
  const under = el.previousElementSibling;
  if (under) under.style.transform = 'scale(' + (0.955 + 0.045 * k).toFixed(4) + ')';
}
function move(el, from, to, ms, done) {
  if (!el.animate || (window.HS && window.HS.calm)) { done(); return; }
  let over = false;
  const end = () => { if (!over) { over = true; done(); } };
  el.animate([{ transform: from }, { transform: to }], { duration: ms, easing: 'cubic-bezier(.22,.8,.24,1)' }).onfinish = end;
  setTimeout(end, ms + 80);                 // a phone that drops the finish event still moves on
}
function decideTop(act, vx) {
  const el = $('ab-cards').querySelector('.ab-card:not([inert]):not(.end)');
  if (!el || BUSY || !MODEL) return;
  BUSY = true;
  const id = el.getAttribute('data-id'), side = act === 'approve' ? 1 : -1, dx = DRAG.dx || 0, wide = window.innerWidth;
  lean(el, dx || side * 1);
  el.querySelector(act === 'approve' ? '.yes' : '.no').style.opacity = 1;
  const under = el.previousElementSibling;
  if (under) { under.style.transform = ''; move(under, 'scale(.955)', 'scale(1)', 240, () => {}); }
  apply(id, act, false);                    // saved first: the window lights while the card leaves
  const from = 'translate3d(' + dx + 'px,0,0) rotate(' + dx * 0.035 + 'deg)', to = 'translate3d(' + side * (wide + 80) + 'px,0,0) rotate(' + side * 14 + 'deg)';
  move(el, from, to, vx ? 200 : 260, () => { el.remove(); BUSY = false; DRAG.dx = 0; renderDeck(MODEL); });
}
function wireDeck() {
  const box = $('ab-cards');
  box.addEventListener('pointerdown', (e) => {
    const el = e.target.closest('.ab-card');
    if (!el || el.inert || el.classList.contains('end') || BUSY || e.target.closest('a') || (e.pointerType === 'mouse' && e.button)) return;
    Object.assign(DRAG, { id: e.pointerId, x0: e.clientX, y0: e.clientY, dx: 0, t0: e.timeStamp, el, on: false });
  });
  box.addEventListener('pointermove', (e) => {
    if (!DRAG.el || e.pointerId !== DRAG.id) return;
    const dx = e.clientX - DRAG.x0, dy = e.clientY - DRAG.y0;
    if (!DRAG.on) {
      if (Math.abs(dy) > 10 && Math.abs(dy) > Math.abs(dx)) { DRAG.el = null; return; }
      if (Math.abs(dx) < 7) return;
      DRAG.on = true;
      try { box.setPointerCapture(e.pointerId); } catch (_) { /* the drag still works */ }
    }
    DRAG.dx = dx;
    lean(DRAG.el, dx);
  });
  const up = (e) => {
    const el = DRAG.el;
    if (!el || e.pointerId !== DRAG.id) return;
    DRAG.el = null;
    const dx = DRAG.dx, v = dx / Math.max(1, e.timeStamp - DRAG.t0);
    if (e.type === 'pointerup' && (Math.abs(dx) > 96 || (Math.abs(dx) > 34 && Math.abs(v) > 0.45))) { decideTop(dx > 0 ? 'approve' : 'skip', v); return; }
    DRAG.dx = 0;
    if (dx) { lean(el, 0); move(el, 'translate3d(' + dx + 'px,0,0) rotate(' + dx * 0.035 + 'deg)', 'none', 220, () => {}); }
  };
  box.addEventListener('pointerup', up);
  box.addEventListener('pointercancel', up);
  $('deck-skip').addEventListener('click', () => decideTop('skip'));
  $('deck-yes').addEventListener('click', () => decideTop('approve'));
  $('deck-undo').addEventListener('click', () => {
    const q = MODEL && !BUSY && lastDecided(MODEL, readStore());
    if (!q) return;
    const side = readStore().decisions[q.id].s === 'approve' ? 1 : -1;
    apply(q.id, 'undo', true);
    const el = $('ab-cards').querySelector('.ab-card:not([inert])');     // the shop that comes back on top comes from the side it left to
    if (el && el.getAttribute('data-id') === q.id) move(el, 'translate3d(' + side * (window.innerWidth + 40) + 'px,0,0) rotate(' + side * 10 + 'deg)', 'none', 260, () => {});
  });
}

// ---------------------------------------------------------------------------------------------- to call
// What happened on each call, on this phone only and in its own key: the file for the PC ('agency.bot.v1') keeps its shape.
const CALLS = 'agency.bot.calls';
const RESULTS = [['none', 'No answer'], ['no', 'Not now'], ['yes', 'Yes']];
function readCalls() { try { const o = JSON.parse(localStorage.getItem(CALLS) || '{}'); return o && typeof o === 'object' && !Array.isArray(o) ? o : {}; } catch (_) { return {}; } }
/** the before-and-after page (../agency/melt.html) with this shop filled in; b = what they have now */
function meltHref(q) { return '../agency/melt.html#' + new URLSearchParams({ n: q.name, t: q.trade || '', w: q.town || '', b: q.site === 'none' || q.site === 'down' ? 'none' : 'own' }); }
function renderCalls(m) {
  const st = readStore(), done = readCalls(), ul = $('ab-calls'), find = ul.getAttribute('data-find');
  const all = m.queue.filter((q) => (st.decisions[q.id] || {}).s === 'approve' && q.channel === 'call');
  const n = all.filter((q) => done[q.id]).length, wait = all.filter((q) => !done[q.id]).concat(all.filter((q) => done[q.id]));
  const pay = m.steps.find((s) => s.id === 'deposit');
  setText('ready-h', all.length ? 'To call' : 'Next');
  setText('calls-n', all.length ? n + ' of ' + all.length + ' called' : '');
  ul.hidden = !all.length;
  ul.replaceChildren(...(OPEN.calls ? wait : wait.slice(0, SHOW.calls)).map((q) => h('li', { class: 'ab-call', 'data-id': q.id },
    h('p', { class: 'ab-q-name', text: q.name }),
    h('a', { class: 'ab-web', href: find + encodeURIComponent([q.name, q.town, 'phone number'].filter(Boolean).join(' ')), target: '_blank', rel: 'noopener noreferrer', 'aria-label': 'Find the number of ' + q.name, text: 'Find number' }),
    h('p', { class: 'ab-q-meta', text: [q.trade, q.town].filter(Boolean).map((x) => x.charAt(0).toUpperCase() + x.slice(1)).join(' \u00b7 ') }),
    h('a', { class: 'ab-web', href: meltHref(q), 'aria-label': 'Show ' + q.name + ' a before and after', text: 'Show them' }),
    h('div', { class: 'ab-res', role: 'group', 'aria-label': 'How the call to ' + q.name + ' went' }, ...RESULTS.map(([k, t]) =>
      h('button', { class: 'hs-btn', type: 'button', 'data-res': k, 'aria-pressed': done[q.id] === k ? 'true' : 'false', text: t }))),
    done[q.id] === 'yes' && pay ? h('p', { class: 'ab-call-next', text: pay.text }) : null)));
  more('calls-more', 'calls', all.length, SHOW.calls, 'to call');
}
function onCallClick(e) {
  const b = e.target.closest('button[data-res]');
  if (!b || !MODEL) return;
  const id = b.closest('li').getAttribute('data-id'), k = b.getAttribute('data-res'), o = readCalls();
  if (o[id] === k) delete o[id]; else o[id] = k;                  // a second tap takes it back
  try { localStorage.setItem(CALLS, JSON.stringify(o)); } catch (_) { /* this browser cannot save it */ }
  renderCalls(MODEL);
  renderRoad(MODEL);
  const again = document.querySelector('#ab-calls li[data-id="' + CSS.escape(id) + '"] button[data-res="' + k + '"]');
  if (again) again.focus({ preventScroll: true });
}

// ---------------------------------------------------------------------------------------------- ready to send
function exportedAt() { try { return localStorage.getItem(EXPORTED) || ''; } catch (_) { return ''; } }
function renderReady(m) {
  const st = readStore(), c = C.decisionCounts(st, m.queue), ts = Object.values(st.decisions).map((d) => d.t).sort();
  const sent = m.stages.filter((s) => ['sent', 'replied', 'call', 'won'].includes(s.id)).reduce((a, s) => a + s.n, 0);
  const rows = [
    [c.approve > 0, 'A yes to at least one shop', c.approve ? c.approve + ' approved on this phone' : 'Swipe a shop right, or tap Approve'],
    [ts.length > 0 && exportedAt() >= ts[ts.length - 1], 'Your choices in a file', 'Export them below, then bring the file to the PC'],
    [m.senderReady, 'Your name and address on the emails', m.senderReady ? 'Set on the PC' : 'The law asks for them. Set once on the PC'],
    [sent > 0, 'Your word to start', 'Nothing goes out by itself. You send each one']];
  $('ab-ready-sec').hidden = !c.approve;     // nothing to call or send before the first yes
  renderCalls(m);
  setText('ready-n', rows.filter((r) => r[0]).length + ' of ' + rows.length);
  $('ab-ready').replaceChildren(...rows.map(([ok, t, d]) => h('li', { class: 'hs-row' + (ok ? ' done' : '') },
    h('b', {}, h('span', { class: 'sr-only', text: ok ? 'Done: ' : 'To do: ' }), t), h('small', { text: d }), h('i', { class: 'ab-tick', 'aria-hidden': 'true', text: ok ? '\u2713' : '' }))));
  const n = Object.keys(st.decisions).length, ex = $('ab-export');
  ex.disabled = !n;
  ex.textContent = n ? 'Export my decisions (' + n + ')' : 'Export my decisions';
}

// ---------------------------------------------------------------------------------------------- sections
function renderStatus(m) {
  const main = $('ab-status-main'), sub = $('ab-status-sub'), box = $('ab-status');
  if (!m.ok) {
    box.className = 'ab-status empty';
    main.textContent = 'The agency bot has not published data yet.';
    sub.hidden = false;
    sub.textContent = 'It writes this page\'s numbers every night (python tools/agency_bot.py). Nothing here is a sample: until it runs, there is nothing to show.';
    return;
  }
  box.className = 'ab-status' + (m.status === 'stale' ? ' stale' : '');
  main.textContent = (m.status === 'stale' ? 'Last run: ' : 'Updated ') + m.madeText + ' (' + m.ageText + ') \u00b7 ' + m.area.label;
  sub.hidden = false;
  sub.textContent = m.status === 'stale'
    ? 'These numbers are more than ' + C.STALE_HOURS + ' hours old. They update when the PC is on again and the nightly run works.'
    : '';
  if (!sub.textContent) sub.hidden = true;
}

function renderKpis(m) {
  const mo = m.money, p = m.pipeline;
  setText('k-collected', C.money(mo.collected));
  setText('k-collected-cap', (mo.thisMonth != null ? C.money(mo.thisMonth) + ' this month' : 'this month unknown') + (m.goal ? ' \u00b7 goal ' + C.money(m.goal) + '/mo' : ''));
  setText('k-mrr', C.money(mo.mrr));
  setText('k-clients', String(mo.clients));
  setText('k-clients-cap', mo.clients ? 'paying clients' : (mo.source || 'no one signed yet'));
  setText('k-pipe', C.money(p.firstYear));
  setText('k-pipe-cap', 'first year, if all ' + p.open + ' open leads signed \u00b7 forecast ' + C.money(p.forecast) + ' (not money)');
  setText('fold-money', mo.clients ? C.money(mo.collected) + ' collected' : 'No clients yet');
}

function renderPipeline(m) {
  const p = m.pipeline;
  setText('pipe-cap', C.plural(p.open, 'open lead') + ' \u00b7 ' + C.plural(p.waiting, 'draft') + ' waiting for your OK');
  const ol = $('ab-stages');
  ol.replaceChildren(...m.main.map((s) => h('li', { class: 'ab-stage' + (s.n ? '' : ' zero') },
    h('span', { class: 'ab-stage-name', text: s.label }),
    h('span', { class: 'ab-stage-bar', 'aria-hidden': 'true' }, h('i', { style: 'width:' + s.pct + '%' })),
    h('span', { class: 'ab-stage-n', text: String(s.n) }),
    h('span', { class: 'ab-stage-usd', text: s.usd ? C.money(s.usd) : '$0' }))));
  setText('pipe-other', 'Skipped ' + m.skipped + ' \u00b7 Do not contact ' + m.dnc + '. Dollar figures are the first year (setup + 12 months) of the package each lead fits.');
  setText('pipe-ias', C.money(p.firstYear) + ' in the first year (' + C.money(p.setup) + ' setup + ' + C.money(p.monthly) + '/mo)');
  setText('pipe-forecast', 'Forecast: ' + C.money(p.forecast) + '. ' + (p.note || 'A forecast, not money.'));
}

function renderSteps(m) {
  setText('steps-cap', m.stepsDone + ' of ' + m.steps.length + ' done');
  setText('fold-steps', m.stepsDone + ' of ' + m.steps.length + ' steps');
  $('steps-bar').style.width = (m.steps.length ? Math.round((m.stepsDone / m.steps.length) * 100) : 0) + '%';
  $('ab-steps').replaceChildren(...m.steps.map((s, i) => h('li', { class: 'ab-step' + (s.done ? ' done' : '') + (s.now ? ' now' : '') },
    h('span', { class: 'ab-step-n', 'aria-hidden': 'true', text: s.done ? '\u2713' : String(i + 1) }),
    h('span', { class: 'ab-step-t' }, s.done ? h('span', { class: 'sr-only', text: 'Done: ' }) : null, s.now ? h('span', { class: 'sr-only', text: 'Now: ' }) : null, s.text),
    s.now ? h('span', { class: 'm-who you', text: 'Now' }) : h('span', { class: 'ab-step-pad', 'aria-hidden': 'true' }))));
}

function more(id, key, n, show, word) {
  const b = $(id);
  b.hidden = n <= show;
  b.textContent = OPEN[key] ? 'Show fewer' : 'Show all ' + n + ' ' + word;
  b.setAttribute('aria-expanded', OPEN[key] ? 'true' : 'false');
}

function siteChip(it) { return h('span', { class: 'ab-chip ' + it.siteTone, text: it.siteWord }); }

function renderQueue(m) {
  const st = readStore();
  const c = C.decisionCounts(st, m.queue);
  setText('queue-cap', m.queue.length ? (c.open + ' to decide \u00b7 ' + c.approve + ' approved \u00b7 ' + c.skip + ' skipped (on this device)') : 'Nothing waiting. The bot adds the best new leads every night.');
  setText('fold-queue', String(m.queue.length));
  setText('queue-sheet', (m.privateSheet || 'data/agency_bot/today.html').split(' (')[0]);
  const rdy = $('queue-ready');
  rdy.hidden = m.senderReady || !m.queue.length;
  rdy.textContent = 'Not ready to send yet: every email needs your name, agency name, email and postal address (agency/config.json on the PC). You can still approve and call.';
  const ul = $('ab-queue');
  const rows = OPEN.queue ? m.queue : m.queue.slice(0, SHOW.queue);
  ul.replaceChildren(...rows.map((q) => {
    const d = st.decisions[q.id];
    const meta = [q.town, q.trade].filter(Boolean).join(' \u00b7 ');
    const row = h('li', { class: 'ab-q' + (d ? ' decided ' + d.s : ''), 'data-id': q.id },
      h('div', { class: 'ab-q-main' },
        h('p', { class: 'ab-q-name', text: q.name }),
        h('p', { class: 'ab-q-meta', text: meta }),
        h('p', { class: 'ab-q-tags' }, siteChip(q), h('span', { class: 'ab-chip gray', text: q.channelWord }),
          q.package ? h('span', { class: 'ab-chip gray', text: q.package }) : null,
          q.ready ? h('span', { class: 'ab-chip green', text: 'Ready to send' }) : null),
        q.why.length ? h('ul', { class: 'ab-why' }, ...q.why.map((w) => h('li', { text: w }))) : null,
        q.domain ? h('p', { class: 'ab-lead-web' }, 'Website: ', q.href ? h('a', { class: 'ab-web', href: q.href, rel: 'noopener noreferrer', target: '_blank', text: q.domain }) : h('span', { class: 'ab-web plain', text: q.domain })) : null,
        h('p', { class: 'ab-q-next', text: d ? (d.s === 'approve' ? 'Approved on this device. Export, then send it from your own email or phone.' : 'Skipped on this device.') : q.next })),
      h('div', { class: 'ab-q-act' }, d
        ? [h('span', { class: 'ab-done ' + d.s, text: d.s === 'approve' ? 'Approved' : 'Skipped' }),
           h('button', { class: 'hs-btn', type: 'button', 'data-act': 'undo', 'data-id': q.id, 'aria-label': 'Undo for ' + q.name, text: 'Undo' })]
        : [h('button', { class: 'hs-btn', type: 'button', 'data-act': 'approve', 'data-id': q.id, 'aria-label': 'Approve ' + q.name, text: 'Approve' }),
           h('button', { class: 'hs-btn', type: 'button', 'data-act': 'skip', 'data-id': q.id, 'aria-label': 'Skip ' + q.name, text: 'Skip' })]));
    return row;
  }));
  more('queue-more', 'queue', m.queue.length, SHOW.queue, 'drafts');
}

function renderTop(m) {
  setText('fold-top', String(m.top.length));
  setText('top-cap', m.top.length ? 'Ranked by what they are likely to pay and how much they need a site. Search the name on Google before you call.' : 'No leads yet.');
  more('top-more', 'top', m.top.length, SHOW.top, 'top leads');
  $('ab-top').replaceChildren(...(OPEN.top ? m.top : m.top.slice(0, SHOW.top)).map((t, i) => {
    const meta = [t.town, t.trade].filter(Boolean).join(' \u00b7 ');
    const web = t.domain ? (t.href ? h('a', { class: 'ab-web', href: t.href, rel: 'noopener noreferrer', target: '_blank', text: t.domain }) : h('span', { class: 'ab-web plain', text: t.domain })) : null;
    return h('li', { class: 'ab-lead' },
      h('div', { class: 'ab-lead-head' },
        h('span', { class: 'ab-rank', 'aria-hidden': 'true', text: String(i + 1) }),
        h('div', { class: 'ab-lead-title' }, h('p', { class: 'ab-lead-name', text: t.name }), h('p', { class: 'ab-lead-meta', text: meta })),
        h('span', { class: 'ab-score' }, h('b', { text: String(t.score) }), h('small', { text: 'score' }))),
      h('p', { class: 'ab-q-tags' }, siteChip(t), h('span', { class: 'ab-chip gray', text: t.stageWord }), h('span', { class: 'ab-chip gray', text: t.channelWord })),
      t.why.length ? h('ul', { class: 'ab-why' }, ...t.why.map((w) => h('li', { text: w }))) : null,
      h('p', { class: 'ab-lead-pkg' }, h('b', { text: t.package || 'Package' }), ' ' + (t.setup != null ? C.money(t.setup) : '') + (t.monthly != null ? ' + ' + C.money(t.monthly) + '/mo' : '')),
      web ? h('p', { class: 'ab-lead-web' }, 'Website: ', web) : null,
      t.next ? h('p', { class: 'ab-lead-next' }, h('b', { text: 'Next: ' }), t.next) : null);
  }));
}

function renderOffers(m) {
  const low = Math.min(...m.offers.map((o) => o.setup).filter((x) => x > 0));
  setText('fold-offers', Number.isFinite(low) ? 'from ' + C.money(low) : '');
  $('ab-offers').replaceChildren(...m.offers.map((o) => h('article', { class: 'm-offer' },
    h('h3', { class: 'm-offer-name', text: o.name }),
    h('div', { class: 'm-offer-price' }, h('span', { class: 'big', text: (o.from ? 'from ' : '') + C.money(o.setup) }), h('span', { class: 'unit', text: 'setup' })),
    h('div', { class: 'm-offer-care' }, '+ ' + C.money(o.monthly) + ' ', h('span', { text: '/ month' + (o.minMonths ? ' \u00b7 ' + o.minMonths + ' months minimum' : '') })),
    o.bestFor ? h('p', { class: 'ab-best', text: 'Best for: ' + o.bestFor }) : null,
    o.pitch ? h('p', { text: o.pitch }) : null)));
}

function renderSources(m) {
  const p = m.pool;
  setText('fold-src', p.businesses.toLocaleString('en-US') + ' shops');
  setText('src-cap', (m.area.about ? 'Area: ' + m.area.about + '. ' : '') + 'Free, public map data. No paid lists, no logins, nobody contacted by the bot.');
  const funnel = [['Found', p.found], ['Different businesses', p.businesses], ['Can be contacted', p.eligible]];
  $('ab-funnel').replaceChildren(...funnel.map(([k, v]) => h('li', {}, h('span', { class: 'k', text: k }), h('span', { class: 'v', text: v.toLocaleString('en-US') }))),
    ...p.excluded.map((e) => h('li', { class: 'minor' }, h('span', { class: 'k', text: 'Left out: ' + e.why }), h('span', { class: 'v', text: e.n.toLocaleString('en-US') }))),
    h('li', { class: 'minor' }, h('span', { class: 'k', text: 'Websites checked tonight' }), h('span', { class: 'v', text: p.checked.tried.toLocaleString('en-US') })));
  const tot = Math.max(1, p.site.reduce((a, s) => a + s.n, 0));
  $('ab-sites').replaceChildren(...p.site.map((s) => h('li', {},
    h('span', { class: 'k', text: s.label }),
    h('span', { class: 'ab-site-bar', 'aria-hidden': 'true' }, h('i', { class: C.siteTone(s.id), style: 'width:' + (s.n ? Math.max(2, Math.round((s.n / tot) * 100)) : 0) + '%' })),
    h('span', { class: 'v', text: s.n.toLocaleString('en-US') }))));
  $('ab-sources').replaceChildren(...m.sources.map((s) => h('li', {},
    h('span', { class: 'k', text: s.label + (s.asOf ? ' (' + s.asOf + ')' : '') + (s.note ? ': ' + s.note : '') }),
    h('span', { class: 'v', text: s.rows.toLocaleString('en-US') }))));
  setText('ab-never', m.never);
  setText('ab-foot', (m.credit ? m.credit + '. ' : '') + 'Numbers from agency_bot.json (agency/bot.py), ' + m.madeText + '.');
}

function renderAll(m) {
  renderStatus(m);
  renderHero(m);
  document.querySelectorAll('.ab-data').forEach((e) => { e.hidden = !m.ok; });
  if (!m.ok) return;
  renderDeck(m);
  renderReady(m);
  renderKpis(m);
  renderPipeline(m);
  renderSteps(m);
  renderQueue(m);
  renderTop(m);
  renderOffers(m);
  renderSources(m);
}

// ---------------------------------------------------------------------------------------------- the owner's taps
function apply(id, act, deck) {             // one place saves a choice; every part of the page follows
  let st = readStore();
  st = act === 'undo' ? C.undo(st, id) : C.decide(st, id, act, new Date().toISOString());
  const saved = writeStore(st), q = MODEL.queue.find((x) => x.id === id);
  renderHero(MODEL);
  renderReady(MODEL);
  renderQueue(MODEL);
  if (deck) renderDeck(MODEL);
  setText('ab-live', (q ? q.name + ': ' : '') + (act === 'undo' ? 'decision undone' : act === 'approve' ? 'approved' : 'skipped') + (saved ? '' : ' (this browser cannot save it)'));
}
function onQueueClick(e) {
  const b = e.target.closest('button[data-act]');
  if (!b || !MODEL) return;
  const id = b.getAttribute('data-id');
  apply(id, b.getAttribute('data-act'), true);
  const again = document.querySelector('#ab-queue li[data-id="' + CSS.escape(id) + '"] button');
  if (again) again.focus();
}

function onExport() {
  const st = readStore();
  if (!Object.keys(st.decisions).length) return;
  const doc = C.exportDoc(st, new Date());
  const blob = new Blob([JSON.stringify(doc, null, 1) + '\n'], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = h('a', { href: url, download: C.exportName(MODEL && MODEL.day) });
  a.hidden = true;
  document.body.append(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 1000);
  try { localStorage.setItem(EXPORTED, doc.made); } catch (_) { /* the list just does not tick */ }
  if (MODEL && MODEL.ok) renderReady(MODEL);
  setText('ab-live', 'Exported ' + C.plural(Object.keys(doc.decisions).length, 'decision'));
}

async function start() {
  startStreet();
  wireDeck();
  $('ab-queue').addEventListener('click', onQueueClick);
  $('ab-export').addEventListener('click', onExport);
  $('deck-export').addEventListener('click', onExport);
  $('queue-more').addEventListener('click', () => { OPEN.queue = !OPEN.queue; if (MODEL) renderQueue(MODEL); });
  $('ab-calls').addEventListener('click', onCallClick);
  $('calls-more').addEventListener('click', () => { OPEN.calls = !OPEN.calls; if (MODEL) renderCalls(MODEL); });
  $('top-more').addEventListener('click', () => { OPEN.top = !OPEN.top; if (MODEL) renderTop(MODEL); });
  const doc = await load();
  MODEL = C.buildModel(doc, new Date());
  renderAll(MODEL);
  window.AGENCYBOT = { ready: () => true, model: () => MODEL };
}

start().catch(() => {
  MODEL = C.buildModel(null);
  renderAll(MODEL);
  window.AGENCYBOT = { ready: () => true, model: () => MODEL };
});
