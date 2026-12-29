// THE WALL (lane d-wall 12-26): the way in to every data hub. Reads one small file (nq/hubs/wall.json) and draws, in this order: the three that
// matter today with the reason (the Today tab), then every hub in one picture grid under its topic (the All hubs tab, owner 12-27: "an easy way to
// see all of the hubs"): names only, three beside each other on a phone. A topic's chip shows that topic with one live fact each and a favorite star,
// "Flip through" (one hub at a time, full screen, the real 3D view running), and on a computer the real view inside the tile while the mouse
// rests on it. Text only, never markup from data. The ten plain links in data.html stay for a phone without a script. Test hook: window.WALL.
import core from './core.js?v=2';
import { etNow, three, reason, nextUp, isNew, ahead, clock, nice } from './today3.js?v=1';
const { h, icon, prefs } = core, $ = (s) => document.getElementById(s), here = (rel) => new URL(rel, document.baseURI).href;
const W = window.WALL = { ready: false, hubs: 0, three: [], shelf: '', err: '', live: 0 };
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches || (window.OlyPerf && window.OlyPerf.tier === 'off');
const NS = 'http://www.w3.org/2000/svg', svg = (tag, a) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); return e; };
let wall = null, now = etNow(), old = '', pick = '', redraw = () => {};

/* ---------------------------------------------------------------- pieces */
const seen = () => (prefs.get('wall') || {});
/** what a tile said when he last opened it; a hub he never opened is not "changed", it is just there */
const told = () => (prefs.get('told') || {}), changed = (x) => { const t = told()[x.id]; return !!t && !!x.fact && t !== x.fact; };
function opened(id) { const x = wall.hubs.find((y) => y.id === id); if (x && x.fact) prefs.set('told', { ...told(), [id]: x.fact }); const s = { ...seen(), [id]: now.day }; prefs.set('wall', s); if (prefs.visit) prefs.visit(id); }
/** his favorites are one list for the whole Data page: the star here and the star in Arrange are the same star */
function star(x, cls) {
  const b = h('button', { type: 'button', class: `wl-star ${cls || ''}`, 'aria-pressed': prefs.isFav(x.id), 'aria-label': `Favorite: ${x.name}`, onclick: (e) => { e.preventDefault(); e.stopPropagation(); prefs.fav(x.id); for (const o of document.querySelectorAll('.wl-star')) if (o.dataset.id === x.id) o.setAttribute('aria-pressed', prefs.isFav(x.id)); mine(); } }, icon('star'));
  b.dataset.id = x.id; return b;
}
function spark(v) {
  const lo = Math.min(...v), hi = Math.max(...v), y = (n) => (30 - 26 * (hi > lo ? (n - lo) / (hi - lo) : .5)).toFixed(1), d = v.map((n, i) => `${i ? 'L' : 'M'}${(i / (v.length - 1) * 160).toFixed(1)} ${y(n)}`).join('');
  const s = svg('svg', { class: 'wl-spark', viewBox: '0 0 160 34', preserveAspectRatio: 'none', 'aria-hidden': 'true' }); s.append(svg('path', { d, 'vector-effect': 'non-scaling-stroke' })); return s;
}
/** a hub's picture; one that has none yet gets its name on its own colour, never a broken image */
function picture(x, big) {
  const box = h('span', { class: 'wl-pic' });
  const none = () => { box.setAttribute('data-none', ''); box.replaceChildren(h('i', { text: x.name.replace(/^The /, '').slice(0, 1) })); };
  if (!x.img) { none(); return box; }
  const im = h('img', { alt: '', width: 480, height: 529, loading: big ? 'eager' : 'lazy', decoding: 'async' }); if (big) im.fetchPriority = 'high'; im.onerror = none; im.src = here(big && x.big ? x.big : x.img); box.append(im); return box;
}
const says = (x) => (x.next && nextUp(x, now)) || x.fact || x.line;
const paint = (el, x) => { el.style.setProperty('--c', x.c); el.style.setProperty('--cl', x.cl); return el; };
function tile(x) {
  const pic = picture(x), a = h('a', { class: 'wl-t', href: here(x.href), 'data-id': x.id, onclick: () => opened(x.id) }, pic, h('b', { text: x.name }), h('span', { class: 'wl-say', text: says(x) }));
  if (x.spark && x.img) pic.append(spark(x.spark));
  if (isNew(x, now) && !seen()[x.id] && wall.hubs.filter((y) => isNew(y, now)).length * 3 < wall.hubs.length)   // when most of the wall is new, the word says nothing; the picker still lists them
    pic.append(h('em', { class: 'wl-new', text: 'New' })); else if (changed(x)) pic.append(h('em', { class: 'wl-new', text: 'Changed' }));
  if (waits(x)) pic.append(mark());
  peek(a, pic, x); return paint(h('li', {}, a, star(x)), x);
}

/* ---------------------------------------------------------------- old NQ bars: said once, a small clock on the hubs that wait for them */
// the hubs that speak about the newest NQ sessions; those built on years of bars are as true as ever, so they carry no mark
const BARS = ['terrain', 'liquidity', 'magnets', 'river', 'twins', 'dataroom', 'mood', 'web', 'dollar', 'cryptopulse'];
/** the last day with NQ bars when at least two weekdays went by without any, else '' (pure, tested) */
export function oldBars(w, day) {
  const last = ((w.hubs || []).find((x) => x.id === 'terrain') || {}).d; if (!last || !day) return '';
  let n = 0; for (let t = Date.parse(last + 'T12:00:00Z') + 864e5; t < Date.parse(day + 'T12:00:00Z'); t += 864e5) if (new Date(t).getUTCDay() % 6) n++; return n >= 2 ? last : '';
}
const waits = (x) => !!old && BARS.includes(x.id) && !!x.d && x.d <= old, mark = () => h('em', { class: 'wl-wait' }, dial(), h('span', { text: 'Waits for new bars' }));
const dial = () => { const s = svg('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }); s.append(svg('circle', { cx: 12, cy: 12, r: 8.5 }), svg('path', { d: 'M12 7.5V12l3 2' })); return s; };
function drawOld() {
  old = oldBars(wall, now.day); const n = wall.hubs.filter(waits).length; W.old = old ? [old, n] : null;
  for (const p of document.querySelectorAll('[data-old]')) { p.hidden = !old; if (old) p.replaceChildren(dial(), h('span', { text: `Waiting for the trading PC: NQ bars end ${nice(old)}. The ${n} hubs with this clock catch up when it is back on` })); }
}

/* ---------------------------------------------------------------- the door on Today: what he starred or opened last, then every topic */
const recent = () => { const fav = prefs.get('fav'); return prefs.get('recent').map((r) => wall.hubs.find((x) => x.id === r.id)).filter((x) => x && !fav.includes(x.id)); };
const small = (x) => paint(h('li', {}, h('a', { class: 'dt-mini', href: here(x.href), 'data-id': x.id, onclick: () => opened(x.id) }, picture(x), h('b', { text: x.name }))), x);
function door() {
  const box = $('dtMine'); if (!box) return; const fav = prefs.get('fav').map((id) => wall.hubs.find((x) => x.id === id)).filter(Boolean), rec = recent().slice(0, Math.max(0, 8 - fav.length)), row = (t, l) => (l.length ? [h('h2', { text: t }), h('ul', {}, l.map(small))] : []);
  box.replaceChildren(...row('Your favorites', fav), ...row('Opened last', rec)); box.hidden = !box.children.length;
  $('dtTopics').replaceChildren(...wall.shelves.map((s) => { const l = shelfOf(s.id), x = l.find((y) => y.img) || l[0]; return paint(h('li', {}, h('button', { type: 'button', class: 'dt-topic', 'data-s': s.id, onclick: () => { window.DTAB.go('hubs', true); choose(s.id, true); } }, picture(x), h('b', { text: s.name }), h('small', { text: `${l.length} hubs` }))), x); }));
  $('dtDoor').hidden = false;
}

/* ---------------------------------------------------------------- the real 3D view of a hub, in a box: chrome off, touches pass through */
const BARE = '.hub-top,.hub-sheet,.hub-hint,.hub-fallback,.hub-tags,.hub-detail,.hub-sel,.cr-hud,.cr-say,.cr-sheet,.cr-fail,.jv-fab,.jarvis-fab,nav.tabbar{display:none!important}.hub-stage::after{display:none!important}';
let on = null;
function stopLive() { if (!on) return; on.f.remove(); clearTimeout(on.t); on = null; W.live = 0; }
function live(box, x) {
  stopLive(); if (!box || navigator.onLine === false) return;
  const f = h('iframe', { class: 'wl-live', title: `${x.name}, live view`, tabindex: '-1', 'aria-hidden': 'true', src: here(x.href + '?intro=0&peek=1') }); const me = on = { f, t: 0 };
  f.addEventListener('load', () => {
    if (on !== me) return; let tries = 0;
    try { const s = f.contentDocument.createElement('style'); s.textContent = BARE; f.contentDocument.head.append(s); } catch (e) { stopLive(); return; }
    const wait = () => { if (on !== me) return; let ok = false; try { const w = f.contentWindow; ok = w.HUB ? w.HUB.ready && !w.HUB.error : tries > 5 && !!f.contentDocument.querySelector('canvas'); if (w.HUB && w.HUB.error) return stopLive(); } catch (e) { return stopLive(); } if (ok) { f.classList.add('is-on'); W.live = 1; } else if (tries++ < 40) me.t = setTimeout(wait, 250); else stopLive(); };
    wait();
  });
  box.append(f);
}
/** a computer: rest the mouse on a tile for half a second and its real view runs inside the picture; one at a time */
function peek(a, pic, x) {
  if (x.private || !matchMedia('(hover: hover) and (min-width: 760px)').matches) return; let t = 0;
  a.addEventListener('mouseenter', () => { t = setTimeout(() => { if (!calm()) live(pic, x); }, 500); });
  a.addEventListener('mouseleave', () => { clearTimeout(t); if (on && pic.contains(on.f)) stopLive(); });
}

/* ---------------------------------------------------------------- the three that matter today */
function drawThree() {
  const box = $('wlThree'); if (!box) return; const list = three(wall, now, seen()); W.three = list.map((x) => [x.hub.id, x.kind, x.why, x.s]);
  $('wlThreeL').replaceChildren(...list.map((x, i) => { const pic = picture(x.hub, !i), a = h('a', { class: 'wl-day', href: here(x.hub.href), 'data-id': x.hub.id, 'data-kind': x.kind, onclick: () => opened(x.hub.id) }, pic, h('span', { class: 'wl-day-t' }, h('b', { text: x.why }), h('small', { text: x.hub.name }))); peek(a, pic, x.hub); return paint(h('li', {}, a), x.hub); }));
  $('wlWhy').textContent = `Picked from ${wall.hubs.length} hubs: what is coming, or out of its usual range`; box.hidden = false;
  const next = $('dtNext'); if (next && list.some((x) => x.hub.id === 'calendar')) next.hidden = true;                                       // the clock is already up there
}

/* ---------------------------------------------------------------- coming up: the dated things of all hubs in one list */
function drawSoon() {
  const box = $('wlSoon'), days = ahead(wall.soon, now), all = days.flatMap((g) => g.list.map((x) => [g, x])); W.soon = all.length; if (!box) return; box.hidden = !all.length; if (!all.length) return;
  const [g, x] = all.find(([, y]) => y.big) || all[0]; $('wlSoonS').textContent = `${x.t}, ${g.word.replace(',', '')}`;
  $('wlSoonL').replaceChildren(...days.map((d) => h('li', {}, h('h3', {}, d.word.split(', ').map((t) => h('span', { text: t }))), h('ul', {}, d.list.map((y) => { const hub = wall.hubs.find((z) => z.id === y.hub); return h('li', {}, h('a', { class: 'wl-when', href: here(hub.href), 'data-big': !!y.big, onclick: () => opened(hub.id) }, h('b', { text: y.t }), h('small', { text: [y.all ? '' : clock(y.at.slice(11, 16)), y.n].filter(Boolean).join(', ') }))); })))));
}

/* ---------------------------------------------------------------- the shelves */
const shelfOf = (id) => wall.hubs.filter((x) => x.shelf === id);
function shelf(id, name, line, list, whole) {
  const el = h('section', { class: 'wl-s', 'data-s': id, 'data-whole': whole, 'aria-label': name }, h('div', { class: 'wl-s-h' }, h('div', {}, h('h3', { text: name }), line ? h('p', { text: line }) : null)), h('ul', { class: 'wl-row' }, list.map(tile))); el.style.setProperty('--span', String(Math.max(2, Math.min(8, list.length)))); return el;
}
function mine() {   // favorites first, there only when he has some
  const at = $('wlShelves'), old = at.querySelector('[data-s="fav"]'), fav = prefs.get('fav').map((id) => wall.hubs.find((x) => x.id === id)).filter(Boolean);
  if (old) old.remove(); if (fav.length && !pick) at.prepend(shelf('fav', 'Your favorites', '', fav)); door(); options();
}
function options() {
  const s = $('wlChips'), fav = prefs.get('fav').filter((id) => wall.hubs.some((x) => x.id === id)).length, fresh = wall.hubs.filter((x) => isNew(x, now)).length, moved = wall.hubs.filter(changed).length, o = [['', 'All']];
  if (fav) o.push(['fav', 'Favorites']); if (moved) o.push(['moved', `Changed ${moved}`]); for (const x of wall.shelves) o.push([x.id, x.name]); if (fresh && fresh * 3 < wall.hubs.length) o.push(['new7', `New ${fresh}`]);
  s.replaceChildren(...o.map(([v, t]) => h('button', { type: 'button', class: 'ix-chip', 'data-s': v, 'aria-pressed': String(v === pick), text: t, onclick: () => choose(v, true) })));
  const on = s.querySelector('[aria-pressed="true"]'); if (on && s.clientWidth) s.scrollLeft += on.getBoundingClientRect().left - s.getBoundingClientRect().left - 60;
}
export function choose(id, jump) {
  pick = id; W.shelf = id; const at = $('wlShelves'), x = wall.shelves.find((s) => s.id === id);
  if (id === 'fav') at.replaceChildren(shelf('fav', 'Your favorites', '', prefs.get('fav').map((i) => wall.hubs.find((y) => y.id === i)).filter(Boolean), true));
  else if (id === 'moved') at.replaceChildren(shelf('moved', 'Changed since you looked', 'A new number since you last opened it', wall.hubs.filter(changed), true));
  else if (id === 'new7') at.replaceChildren(shelf('new7', 'New this week', 'Built in the last seven days', wall.hubs.filter((y) => isNew(y, now)), true));
  else if (x) at.replaceChildren(shelf(id, x.name, x.line, shelfOf(id), true));
  else { pick = W.shelf = ''; at.replaceChildren(...wall.shelves.map((s) => shelf(s.id, s.name, s.line, shelfOf(s.id)))); }
  if (pick) at.append(h('button', { type: 'button', class: 'ix-btn wl-back', text: `Back to all ${wall.hubs.length} hubs`, onclick: () => choose('', true) }));
  at.toggleAttribute('data-all', !pick); mine(); $('wlH').textContent = pick ? 'Hubs' : 'Every hub'; $('wlN').textContent = String(pick ? at.querySelectorAll('.wl-t').length : wall.hubs.length);
  if (jump) { document.dispatchEvent(new Event('wall:choose')); scrollTo({ top: 0, behavior: 'instant' }); }
}

/* ---------------------------------------------------------------- flip through: one hub at a time, full screen, its real view running */
export function flip(from) {
  const order = [...three(wall, now, seen()).map((x) => x.hub), ...wall.hubs].filter((x, i, a) => a.indexOf(x) === i && x.img), base = pick && pick !== 'fav' && pick !== 'new7' && pick !== 'moved' ? shelfOf(pick).filter((x) => x.img) : order;
  let i = Math.max(0, base.findIndex((x) => x.id === from)), t = 0, y0 = null, busy = 0; const back = document.activeElement;
  const pic = h('div', { class: 'fl-pic' }), name = h('h2', {}), say = h('p', {}), count = h('span', { class: 'fl-n', 'aria-live': 'polite' }), slot = h('span', {}), go = h('a', { class: 'fl-go', text: 'Open it' });
  const box = h('div', { class: 'fl', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Flip through the data hubs' }, pic,
    h('div', { class: 'fl-top' }, count, slot, h('button', { type: 'button', class: 'fl-x', 'aria-label': 'Close', onclick: () => shut() }, icon('x'))),
    h('div', { class: 'fl-say' }, name, say, h('div', { class: 'fl-b' }, h('button', { type: 'button', class: 'fl-x fl-up', 'aria-label': 'The one before', onclick: () => step(-1) }, icon('up')), go, h('button', { type: 'button', class: 'fl-x fl-dn', 'aria-label': 'The next one', onclick: () => step(1) }, icon('up')))));
  const draw = (dir) => {
    const x = base[i], im = h('img', { alt: '', src: here(x.big || x.img) }); stopLive(); clearTimeout(t); paint(box, x); pic.replaceChildren(im); if (dir && !calm()) im.animate([{ transform: `translateY(${dir * 9}%)`, opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 320, easing: 'cubic-bezier(.22,.8,.24,1)' });
    const r = reason(x, now); name.textContent = x.name; say.textContent = r.s >= 20 ? r.why : x.fact ? `${says(x)}. ${x.line}` : x.line; count.textContent = `${i + 1} of ${base.length}`; go.href = here(x.href); go.onclick = () => opened(x.id); slot.replaceChildren(star(x, 'fl-star')); W.flip = x.id;
    if (!x.private && !calm()) t = setTimeout(() => live(pic, x), 700); const nx = base[(i + 1) % base.length]; new Image().src = here(nx.big || nx.img);
  };
  const step = (d) => { i = (i + d + base.length) % base.length; draw(d); };
  const shut = (popped) => { stopLive(); clearTimeout(t); removeEventListener('keydown', key, true); removeEventListener('popstate', pop); box.remove(); document.documentElement.classList.remove('fl-on'); W.flip = ''; if (!popped && history.state && history.state.fl) history.back(); if (back && back.focus) back.focus({ preventScroll: true }); };
  const pop = () => shut(true), key = (e) => { const d = { ArrowDown: 1, ArrowRight: 1, PageDown: 1, ArrowUp: -1, ArrowLeft: -1, PageUp: -1 }[e.key]; if (d) { e.preventDefault(); step(d); } else if (e.key === 'Escape') { e.preventDefault(); shut(); } else if (e.key === 'Tab') { const f = [...box.querySelectorAll('a,button')], k = f.indexOf(document.activeElement); e.preventDefault(); f[(k + (e.shiftKey ? -1 : 1) + f.length) % f.length].focus(); } };
  box.addEventListener('pointerdown', (e) => { y0 = e.target.closest('a,button') ? null : [e.clientX, e.clientY]; });
  box.addEventListener('pointerup', (e) => { if (!y0) return; const dx = e.clientX - y0[0], dy = e.clientY - y0[1], d = Math.abs(dy) > Math.abs(dx) ? dy : dx; y0 = null; if (Math.abs(d) > 40) step(d < 0 ? 1 : -1); });
  box.addEventListener('wheel', (e) => { e.preventDefault(); if (Date.now() < busy || Math.abs(e.deltaY) < 12) return; busy = Date.now() + 600; step(e.deltaY > 0 ? 1 : -1); }, { passive: false });
  addEventListener('keydown', key, true); addEventListener('popstate', pop); history.pushState({ fl: 1 }, ''); document.documentElement.classList.add('fl-on'); document.body.append(box); draw(0); go.focus({ preventScroll: true });
}

/** for the search results: a hub's picture and its live words */
export const about = (id) => { const x = wall && wall.hubs.find((y) => y.id === id); return x ? { img: x.img ? here(x.img) : '', say: says(x), open: () => opened(id) } : null; };

async function start() {
  wall = await core.json('nq/hubs/wall.json'); if (!wall || !wall.hubs || !wall.hubs.length) { document.body.removeAttribute('data-wall'); W.ready = true; return; }                  // no file: the plain links stay
  W.hubs = wall.hubs.length; drawOld(); drawThree(); drawSoon(); choose('');
  const tab = window.DTAB; $('dtTabN').textContent = String(wall.hubs.length); $('dtAllN').textContent = `${wall.hubs.length} pictures on one page`; $('dtAll').hidden = false; $('dtAll').addEventListener('click', () => tab.go('hubs', true));
  for (const b of ['dtSeek', 'dtAsk']) $(b).addEventListener('click', () => { tab.go('hubs', true); $('lxQ').focus(); });
  if (tab && tab.pick) choose(tab.pick); $('wlFlip').addEventListener('click', () => flip());
  $('wlTop').hidden = false; document.body.setAttribute('data-wall', '');   // set again: a slow network may have brought the plain links back
  core.on('prefs', () => { for (const b of document.querySelectorAll('.wl-star')) b.setAttribute('aria-pressed', prefs.isFav(b.dataset.id)); });
  if (tab && tab.y) { const y = tab.y, put = () => scrollTo({ top: y, behavior: 'instant' }); requestAnimationFrame(put); setTimeout(() => { if (Math.abs(scrollY - y) > 4 && !W.moved) put(); }, 400); addEventListener('touchstart', () => { W.moved = 1; }, { once: true, passive: true }); }   // back from a hub: the same spot
  addEventListener('pagehide', stopLive); document.addEventListener('visibilitychange', () => { if (document.hidden) stopLive(); });
  addEventListener('pageshow', (e) => { if (e.persisted) { now = etNow(); drawOld(); drawThree(); drawSoon(); choose(pick); } });                                  // back from a hub: the clock moved, what he opened steps back
  if (new URLSearchParams(location.search).get('flip') != null) flip(new URLSearchParams(location.search).get('flip')); W.ready = true;
}
W.start = start().catch((e) => { document.body.removeAttribute('data-wall'); W.err = String(e && e.stack || e); W.ready = true; });
