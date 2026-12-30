// JARVIS ON EVERY PAGE: TAP ANY NUMBER (owner 2026-12-26). Loaded when he picks "Tap a number" in the sheet, or holds a finger on a number.
// Every number that can be explained gets a thin line under it; a tap opens a small card beside the number, never on it: what it is called here,
// what it means, whether that is good or bad (only from a rule or plain arithmetic), how much luck is in it, what it was the last time he looked,
// and the file it comes from. The page scrolls as always; its own buttons rest until "Done". Hold = one card, no lines.
//   start(any, { base, root, sheet }) -> { on(), at(x, y), off(), get live }       any = window.JARVIS_ANY, sheet() = the sheet's brain
// Answers are made here, on the phone: no AI and no network but the page's own files. Personal: nothing is kept. Text goes in with textContent only.
// Parts: anywhere-numbers.js (finds and names), anywhere-terms.js (means), anywhere-source.js (comes from). Test: tests/jarvis_anywhere_point.cjs
import * as N from './anywhere-numbers.js?v=1';
import * as T from './anywhere-terms.js?v=1';
import * as S from './anywhere-source.js?v=1';
const CSS = `
:host([data-point]) { z-index: 2147482000; }
.pt, .pt * { -webkit-tap-highlight-color: transparent; }
.pn { position: fixed; inset: 0; pointer-events: auto; cursor: help; }
.ln { position: fixed; left: 0; top: 0; height: 2px; border-radius: 1px; background: var(--a); opacity: .85; pointer-events: none; }
.ring { position: fixed; left: 0; top: 0; border-radius: 10px; box-shadow: 0 0 0 2px var(--a), 0 0 22px color-mix(in srgb, var(--a) 40%, transparent); pointer-events: none; }
.ring.two { box-shadow: 0 0 0 2px var(--m); }
.pill { position: fixed; pointer-events: auto; left: 50%; bottom: calc(env(safe-area-inset-bottom) + 14px); transform: translate3d(-50%, 0, 0); display: flex; align-items: center; gap: 6px; max-width: calc(100vw - 24px); padding: 4px 4px 4px 18px; border-radius: 28px;
  background: #05070d; color: #f3f5f8; box-shadow: 0 0 0 1px rgba(143,211,255,.34), 0 10px 34px rgba(0,0,0,.5); font-size: 15px; line-height: 20px; white-space: nowrap; animation: pin .24s var(--sp) backwards; }
.pill span { overflow: hidden; text-overflow: ellipsis; }
.pill button { min-width: 64px; height: 44px; padding: 0 16px; border-radius: 22px; background: rgba(255,255,255,.12); font-weight: 600; flex: none; }
.pill[data-up] { bottom: auto; top: calc(env(safe-area-inset-top) + 10px); }
.pc { position: fixed; left: 0; top: 0; pointer-events: auto; width: min(370px, calc(100vw - 24px)); overflow-y: auto; overscroll-behavior: contain; padding: 14px 16px 12px; border-radius: 20px; outline: none; background: var(--bg); color: var(--t);
  box-shadow: 0 0 0 1px var(--e), 0 18px 50px rgba(0,0,0,.5); animation: cin .22s var(--sp) backwards; transform-origin: var(--ox, 50%) var(--oy, 0); }
:host([data-l="1"]) .pc { box-shadow: 0 0 0 1px rgba(0,0,0,.14), 0 18px 50px rgba(10,24,56,.24); }
.pc .top { display: flex; align-items: flex-start; gap: 8px; }
.pc .ttl { flex: 1; min-width: 0; padding-top: 2px; }
.pc .val { display: block; font-size: 28px; line-height: 1.12; font-weight: 600; letter-spacing: -.02em; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.pc .lab { display: block; margin-top: 2px; font-size: 15px; line-height: 20px; color: var(--m); overflow-wrap: anywhere; }
.pc .x { color: var(--m); margin: -4px -8px 0 0; }
.pc .what { margin-top: 10px; font-size: 16px; line-height: 1.42; }
.pc .j { display: flex; gap: 10px; margin-top: 10px; font-size: 16px; line-height: 1.38; font-weight: 600; }
.pc .j::before { content: ""; flex: none; width: 10px; height: 10px; margin-top: 6px; border-radius: 50%; background: var(--k, var(--m)); }
.pc .j[data-w=good] { --k: #35c98a; } .pc .j[data-w=bad] { --k: #ff5c6c; } .pc .j[data-w=watch] { --k: #ff9340; } .pc .j[data-w=info] { --k: var(--a); }
.pc .more { margin-top: 8px; display: grid; gap: 6px; font-size: 15px; line-height: 1.4; }
.pc .src { margin-top: 10px; font-size: 13px; line-height: 18px; color: var(--m); }
.pc .bar { height: 6px; margin-top: 10px; border-radius: 3px; background: var(--c); overflow: hidden; }
.pc .bar i { display: block; height: 100%; border-radius: 3px; background: var(--a); }
.pc .do { display: flex; gap: 8px; margin-top: 12px; }
.pc .do button { flex: 1; min-height: 44px; padding: 0 10px; border-radius: 22px; background: var(--c); font-size: 15px; font-weight: 500; }
.pc .do .ask { background: var(--t); color: var(--bg); font-weight: 600; }
.pc .do .ear { flex: 0 0 44px; padding: 0; display: grid; place-items: center; }
.pc .do .ear[aria-pressed=true] { background: var(--a); color: #04121f; }
.pc :empty:not(i):not(svg *) { display: none; }
@keyframes pin { from { opacity: 0; } }
@keyframes cin { from { opacity: 0; transform: translate3d(var(--tx), var(--ty), 0) scale(.94); } }
@media (min-width: 700px) { .pill { bottom: 24px; } }
@media (prefers-reduced-motion: reduce) { .pc { animation-name: pin; animation-duration: .15s; } .pill { animation-duration: .15s; } }`;
const KEY = 'jarvis.any.num.v1', D = document, W = window;
const mk = (tag, cls, text) => { const n = D.createElement(tag); if (cls) n.className = cls; if (text) n.textContent = text; return n; };
const svg = (d) => { const s = D.createElementNS('http://www.w3.org/2000/svg', 'svg'); for (const [k, v] of Object.entries({ viewBox: '0 0 24 24', width: 20, height: 20, fill: 'none', stroke: 'currentColor', 'stroke-width': 2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true' })) s.setAttribute(k, v); const p = D.createElementNS('http://www.w3.org/2000/svg', 'path'); p.setAttribute('d', d); s.append(p); return s; };
const get = () => { try { return JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (_) { return {}; } };
const put = (o) => { try { localStorage.setItem(KEY, JSON.stringify(o)); } catch (_) { /* not kept */ } };

/** everything the card says about one number. Pure but for the page it reads: also used by the sheet ("Ask about it") */
export function explain(x) {
  const t = T.term(x), j = T.judge(x), sh = T.share(x), lk = T.luck(x), more = []; let demo = false;
  if (sh && !(j && /%/.test(j.t))) more.push(sh.t); if (lk) more.push(lk.t); const usd = T.dollars(x); if (usd) more.push(usd); if (x.el && x.el.nodeType === 1 && N.sample(x.el)) { more.unshift('Practice data: the page shows example numbers here, not yours.'); demo = true; }
  const words = x.prose && x.line && x.line.length > 12 ? x.line : '';
  let what = t ? t.what : '';
  if (!what && words) what = words === N.one(x.full, 150) ? 'That line is all the page says about it.' : `The page says: “${words}”`;
  if (!what) what = x.kind === 'pct' ? `A share out of 100, for “${x.full || x.value}”.` : x.kind === 'clock' ? 'A time of day in New York.' : x.kind === 'date' ? 'A date.' : x.kind === 'name' ? 'Part of a name. On an account, 25K or 50K is the size MFFU calls it by, not money it holds.' : (String(x.line).match(/[a-z]{3,}/gi) || []).length > 4 ? (N.one(x.line, 150) === N.one(x.full, 150) ? 'That line is all the page says about it.' : `It stands here: “${N.one(x.line, 150)}”`) : x.full ? `This page calls it “${x.full}”.` : 'The page puts no words next to this number, so I will not guess what it is.';
  const label = x.prose ? (t ? t.name : N.tidy(sh || (x.label.match(/[a-z]{3,}/gi) || []).length < 2 ? x.line : x.label, 48)) : x.label || (t && t.name) || '', head = x.prose || (x.head || '').length > 30 ? '' : x.head;
  return { demo, label, head: head && head !== label ? head : '', what, j, more, share: sh, moves: t ? t.moves : '', term: t, known: !!t, title: !head || label.indexOf(head) === 0 ? label : label && head.indexOf(label) < 0 ? `${head}, ${label}` : head };
}

export function start(any, cfg) {
  const root = any.root, host = root.host, phone = /^renaissance\/(personal|google)/.test(any.path);
  root.append(mk('style', '', CSS));
  const box = mk('div', 'pt'), pane = mk('div', 'pn'), lines = mk('div'), ring = mk('i', 'ring'), ring2 = mk('i', 'ring two'), pill = mk('div', 'pill'), says = mk('span'), done = mk('button', '', 'Done'), card = mk('section', 'pc');
  lines.setAttribute('aria-hidden', 'true'); says.setAttribute('role', 'status'); done.type = 'button'; pill.append(says, done);
  card.setAttribute('role', 'dialog'); card.setAttribute('aria-label', 'About this number'); card.tabIndex = -1; ring.hidden = ring2.hidden = card.hidden = pill.hidden = true;
  box.append(pane, lines, ring2, ring, pill, card);
  let live = 0, cur = null, first = null, picking = false, raf = 0, seq = 0, talk = null, voice = null, ear = null, skip = 0, down = false, from = null;     // live: 1 = lines and pill, 2 = one card (held)

  /* ---- the marks: only what is on the screen and in front */
  const plainKind = (k) => k !== 'date' && k !== 'name';
  function draw() {
    raf = 0; if (!live) return;
    if (live === 1) {
      const M = N.marks(D, 260), out = []; let k = 0;
      for (const m of M) {
        if (!plainKind(m.p.kind)) continue;
        const b = N.rectOf(m.node, m.p.i, m.p.raw.length); if (b.width < 5 || b.bottom > W.innerHeight || !N.top(D, m.node.parentElement, b)) continue;
        const i = lines.children[k++] || lines.appendChild(mk('i', 'ln')); out.push([i, b]);
      }
      for (const [i, b] of out) { i.style.width = b.width + 'px'; i.style.transform = `translate3d(${b.left}px,${b.bottom - 1}px,0)`; i.hidden = false; }
      while (lines.children.length > k) lines.lastChild.remove();
    }
    hold(ring, cur); hold(ring2, first); place();
  }
  function hold(r, x) { if (!x || !x.node.isConnected) { r.hidden = true; return; } const b = x.rect(); r.hidden = !b.width; r.style.width = b.width + 12 + 'px'; r.style.height = b.height + 8 + 'px'; r.style.transform = `translate3d(${b.left - 6}px,${b.top - 4}px,0)`; }
  const soon = () => { if (!raf) raf = requestAnimationFrame(draw); };
  /* the card stands on the side of the number with more room, never on the number; the pill moves out of its way */
  function place() {
    if (card.hidden || !cur) { pill.removeAttribute('data-up'); base(); return; }
    const b = cur.rect(), vh = W.innerHeight, vw = D.documentElement.clientWidth, w = card.offsetWidth, gap = 12, ft = live === 1 ? foot : 12, wide = vw >= 700;
    card.style.maxHeight = ''; const h = card.offsetHeight; let x, y, ox, oy;
    const right = vw - b.right, below = vh - b.bottom - gap - ft, above = b.top - gap - 12;
    if (wide && (right > w + 28 || b.left > w + 28)) { x = right > w + 28 ? b.right + 16 : b.left - w - 16; y = Math.min(Math.max(12, b.top - 24), vh - h - 12); ox = right > w + 28 ? '0%' : '100%'; oy = b.top - y + 10 + 'px'; }
    else {
      x = Math.min(Math.max(12, b.left + b.width / 2 - w / 2), vw - w - 12); ox = b.left + b.width / 2 - x + 'px';
      if (h <= below || below >= above) { y = b.bottom + gap; oy = '0%'; if (h > below) card.style.maxHeight = Math.max(150, below) + 'px'; }
      else { const hh = Math.min(h, above); if (h > above) card.style.maxHeight = Math.max(150, above) + 'px'; y = b.top - gap - hh; oy = '100%'; }
    }
    y = Math.max(8, Math.min(y, vh - 60)); card.style.setProperty('--ox', ox); card.style.setProperty('--oy', oy); card.style.setProperty('--tx', x + 'px'); card.style.setProperty('--ty', y + 'px'); card.style.transform = `translate3d(${x}px,${y}px,0)`;
    base();
    const cr = y + Math.min(card.offsetHeight, vh); pill.toggleAttribute('data-up', live === 1 && !wide && cr > vh - 70 && y > 90);
  }
  /* the pill stands on the page's tab bar, not on its words */
  function base() { let up = 0; D.querySelectorAll('.tabbar').forEach((t) => { const r = t.getBoundingClientRect(); if (r.height && r.top > W.innerHeight * .7 && r.top < W.innerHeight) up = W.innerHeight - r.top + 10; }); pill.style.bottom = up && !pill.hasAttribute('data-up') ? up + 'px' : ''; foot = up ? up + 60 : 74; }
  let foot = 74;
  const tell = (t) => { says.textContent = t; };

  /* ---- the last time he looked: this phone only, never from Personal or a value marked private */
  function past(x, key) {
    if (phone || !key || x.el.closest('[data-private]')) return '';
    const O = get(), id = any.path + '|' + key, o = O[id], now = Date.now(); let t = '';
    if (o && now - o.t > 6e4 && o.v !== x.value) { const d = x.n - o.n, u = x.kind === 'money'; t = `${S.when(o.t, now).t.replace(' ET', '')} it was ${o.v}.${isFinite(d) && o.k === x.kind && x.kind !== 'clock' ? ` ${d > 0 ? 'Up' : 'Down'} ${u ? '$' : ''}${(+Math.abs(d).toFixed(Math.abs(d) < 10 ? 2 : 0)).toLocaleString('en-US')}${x.kind === 'pct' ? ' points' : ''} since.` : ''}`; }
    else if (o && now - o.t > 36e5 && o.v === x.value) t = `The same as when you looked ${S.when(o.t, now).t.replace(' ET', '')}.`;
    if (!o || now - o.t > 6e4) { O[id] = { t: now, v: x.value, n: x.n, k: x.kind }; const ids = Object.keys(O).sort((a, b) => O[b].t - O[a].t); ids.slice(240).forEach((k) => { delete O[k]; }); put(O); }
    return t;
  }
  function hush() { if (talk) talk.stop(); talk = null; if (ear) ear.setAttribute('aria-pressed', 'false'); }
  async function hear(text) {                                          // he tapped "Read it to me": it speaks even with the voice switched off
    if (ear.getAttribute('aria-pressed') === 'true') return hush();
    const b = ear; b.setAttribute('aria-pressed', 'true'); const V = voice || (voice = await import('./say.js').catch(() => null)), end = () => b.setAttribute('aria-pressed', 'false');
    if (!V) return end(); V.unlock(); if (b.getAttribute('aria-pressed') === 'true') talk = V.say(text, { force: true, onend: end });
  }

  function paint(o) {
    if (!voice) import('./say.js').then((V) => { voice = V; }, () => null);       // here before he taps the ear: an iPhone wants the sound started inside that tap
    hush(); card.textContent = ''; card.scrollTop = 0;
    const top = mk('div', 'top'), ttl = mk('div', 'ttl'), x = mk('button', 'x'); x.type = 'button'; x.setAttribute('aria-label', 'Close this card'); x.append(svg('m6 6 12 12M18 6 6 18')); x.addEventListener('click', shut);
    ttl.append(mk('b', 'val', o.val), mk('span', 'lab', o.lab)); top.append(ttl, x); card.append(top);
    if (o.j) { const j = mk('p', 'j', o.j.t); j.dataset.w = o.j.w; card.append(j); }
    if (o.share && o.share.pct <= 100) { const b = mk('div', 'bar'), i = mk('i'); i.style.width = o.share.pct + '%'; b.append(i); card.append(b); }
    card.append(mk('p', 'what', o.what)); const more = mk('div', 'more'); (o.more || []).forEach((t) => more.append(mk('p', '', t))); card.append(more);
    const src = mk('p', 'src', o.src); card.append(src);
    const act = mk('div', 'do');
    if (o.ask) { const a = mk('button', 'ask', 'Ask about it'); a.type = 'button'; a.addEventListener('click', o.ask); act.append(a); }
    if (o.cmp) { const c = mk('button', '', 'Compare'); c.type = 'button'; c.addEventListener('click', o.cmp); act.append(c); }
    { ear = mk('button', 'ear'); ear.type = 'button'; ear.setAttribute('aria-label', 'Read it to me'); ear.setAttribute('aria-pressed', 'false'); ear.append(svg('M4 9.5v5h3.5L12 19V5L7.5 9.5H4ZM15.5 9a4 4 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11')); ear.addEventListener('click', () => hear([o.val, o.lab, o.j && o.j.t, o.what].concat(o.more || []).filter(Boolean).join('. ').replace(/\.\./g, '.'))); act.append(ear); }
    card.append(act); const fresh = card.hidden; card.hidden = false; if (!fresh) { card.style.animation = 'none'; void card.offsetWidth; card.style.animation = ''; }
    place(); return { more, src };
  }
  function show(x) {
    const my = ++seq;
    if (picking && first && !(first.node === x.node && first.i === x.i)) {
      const r = T.compare(first, x), a = first; picking = false; cur = x; hold(ring, cur);
      paint({ val: `${a.value} and ${x.value}`, lab: [a.full || a.label, x.full || x.label].filter(Boolean).join(' · '), what: r.t, src: '' }); tell('Tap any number'); soon(); return;
    }
    first = null; picking = false; cur = x; const e = explain(x), old = e.demo ? '' : past(x, e.title);
    const ui = paint({ val: x.value, lab: e.title, what: e.what, j: e.j, share: e.share, more: e.more.concat(old || []), src: phone ? 'Stayed on this phone' : 'Looking for its file…',
      ask: () => { const y = x; off(true); cfg.sheet().then((m) => { any.open(); if (m && m.about) m.about(y, e); }); },
      cmp: () => { first = x; picking = true; card.hidden = true; cur = null; if (live === 2) { live = 1; pill.hidden = false; } tell(`Now tap the number to compare with ${x.value}`); soon(); } });
    if (!phone) S.source(x, { root: cfg.root }).then((s) => {
      if (my !== seq) return;
      ui.src.textContent = s && s.found ? s.t : plainKind(x.kind) && !e.demo ? 'No file this page reads holds this exact number, so most likely the page worked it out.' : '';
      if (s && s.found && s.old >= 1 && s.old < 400 && !x.prose && x.kind !== 'clock') ui.src.textContent += '. Read it as history.';
      card.dataset.file = s && s.file || ''; place();
    }).catch(() => { if (my === seq) ui.src.textContent = ''; });
    tell('Tap any number'); soon();
  }
  function shut() { hush(); seq++; if (live === 2) return off(); card.hidden = true; cur = null; ring.hidden = true; soon(); }

  /* his own trading words (CISD, IFVG, a sweep): from STRATEGY.md's word list, read once when the tapping starts */
  let facts = null;
  function words() { if (facts) return; facts = {}; Promise.all([import('./explain.js'), fetch(new URL('./strategy-facts.json', import.meta.url)).then((r) => r.json())]).then(([M, j]) => { facts.x = M.createExplain(j); facts.j = j; }).catch(() => { /* the plain words stay */ }); }
  function rule(t) { const k = facts && facts.x && t.length < 40 && facts.x.find(t), d = k && facts.j.terms[k]; if (!d || !d.def) return null; return { name: /^[a-z]/.test(k) ? k.charAt(0).toUpperCase() + k.slice(1) : k, what: d.def, moves: '', src: /STRATEGY|glossary/i.test(d.src) ? 'From ' + d.src : '' }; }

  /* a word, a drawn picture, or nothing */
  function other(x, y, el) {
    const pic = el && el.closest('canvas,svg,img,video'), big = pic && pic.getBoundingClientRect();
    if (pic && big.width > 90 && big.height > 60) {
      let c = pic, name = ''; for (let up = 0; c && up < 5 && !name; up++, c = c.parentElement) name = N.one(c.getAttribute('aria-label') || c.getAttribute('alt') || '', 260);
      const nm = N.name(pic, '', 0), node = { isConnected: true }, words = name || (nm.head || nm.label ? `The picture “${nm.head || nm.label}”.` : '');
      cur = { value: '', el: pic, node, i: 0, rect: () => { const r = pic.getBoundingClientRect(), t = Math.max(r.top, 60), b = Math.min(r.bottom, W.innerHeight - 80); return b - t > W.innerHeight * .45 ? new DOMRect(x - 12, y - 12, 24, 24) : new DOMRect(r.left + 6, t, r.width - 12, b - t); } };
      seq++; paint({ val: nm.head || nm.label || 'A picture', lab: 'Drawn, so its numbers cannot be tapped', what: words || 'The page gives this picture no words.', src: '' }); soon(); return;
    }
    const t = el && N.one(el.innerText || '', 80), w = t && (T.word(t) || rule(t));
    if (w) { cur = { value: '', el, node: el, i: 0, rect: () => el.getBoundingClientRect() }; seq++; paint({ val: w.name, lab: '', what: w.what, more: w.moves ? ['What moves it: ' + w.moves] : [], src: w.src || '' }); soon(); return; }
    if (!card.hidden) shut(); else if (live === 2) off(); else tell('No number there');
  }

  /* ---- the page rests: a clear pane takes the taps (some pages open links before anyone else hears the tap); scrolling goes through it */
  const mine = (e) => e.composedPath().indexOf(host) >= 0, under = (x, y) => D.elementsFromPoint(x, y).find((n) => n !== host);
  function stop(e) { if (e.type === 'touchend' && down) { down = false; skip = Date.now() + 450; } if (mine(e)) return; e.stopImmediatePropagation(); if (/mousedown|contextmenu|click/.test(e.type)) e.preventDefault(); }
  pane.addEventListener('click', (e) => {
    e.stopPropagation(); if (down || Date.now() < skip) return; const X = e.clientX, Y = e.clientY, x = N.at(D, X, Y);
    if (x && (plainKind(x.kind) || N.at(D, X, Y, 4))) show(x); else other(X, Y, under(X, Y));
  });
  const roller = (x, y) => { for (let n = under(x, y); n && n !== D.body && n !== D.documentElement; n = n.parentElement) { const c = getComputedStyle(n); if (/auto|scroll/.test(c.overflowX) && n.scrollWidth > n.clientWidth + 2) return [n, 1]; if (/auto|scroll/.test(c.overflowY) && n.scrollHeight > n.clientHeight + 2) return [n, 0]; } return null; };
  let R = null, tx = 0, ty = 0;                                      // a strip or a box of the page that scrolls by itself, under the finger
  pane.addEventListener('touchstart', (e) => { const t = e.touches[0]; tx = t.clientX; ty = t.clientY; R = roller(tx, ty); }, { passive: true });
  pane.addEventListener('touchmove', (e) => { if (!R) return; const t = e.touches[0], dx = tx - t.clientX, dy = ty - t.clientY; if (R[2] == null) R[2] = (Math.abs(dx) > Math.abs(dy)) === !!R[1]; if (!R[2]) return; if (e.cancelable) e.preventDefault(); if (R[1]) R[0].scrollLeft += dx; else R[0].scrollTop += dy; tx = t.clientX; ty = t.clientY; }, { passive: false });
  pane.addEventListener('wheel', (e) => { const r = roller(e.clientX, e.clientY); if (r && !(r[1] && !e.deltaX && !e.shiftKey)) { e.preventDefault(); r[0].scrollBy(r[1] ? e.deltaX || e.deltaY : 0, r[1] ? 0 : e.deltaY); } }, { passive: false });
  function keys(e) {
    if (e.key === 'Escape') { e.preventDefault(); e.stopImmediatePropagation(); if (!card.hidden && live === 1) shut(); else off(); return; }
    const d = /^Arrow(Right|Down)$/.test(e.key) ? 1 : /^Arrow(Left|Up)$/.test(e.key) ? -1 : 0; if (!d || live !== 1) return;
    e.preventDefault(); const L = N.marks(D, 260).filter((m) => plainKind(m.p.kind)).map(N.read).filter((x) => N.top(D, x.el, x.rect())); if (!L.length) return;
    const k = cur ? L.findIndex((x) => x.node === cur.node && x.i === cur.i) : -1; show(L[k < 0 ? (d > 0 ? 0 : L.length - 1) : (k + d + L.length) % L.length]); card.focus({ preventScroll: true });
  }
  const QUIET = ['pointerdown', 'pointerup', 'mousedown', 'mouseup', 'touchstart', 'touchend', 'dblclick', 'contextmenu'];
  function wire(on) {
    const f = on ? 'addEventListener' : 'removeEventListener'; QUIET.forEach((n) => W[f](n, stop, true)); W[f]('click', stop, true); W[f]('keydown', keys, true); W[f]('scroll', soon, true); W[f]('resize', soon);
  }
  let watch = null;
  function begin(mode) {
    if (live) { live = Math.min(live, mode); return; }
    live = mode; any.busy = true; host.setAttribute('data-point', ''); host.toggleAttribute('data-away', true); root.append(box); from = D.activeElement; wire(true); pill.hidden = mode === 2;
    watch = new MutationObserver(soon); watch.observe(D.body, { childList: true, subtree: true, characterData: true });
  }
  function off(quiet) {
    if (!live) return; live = 0; seq++; hush(); wire(false); if (watch) watch.disconnect(); cancelAnimationFrame(raf); raf = 0; cur = first = null; picking = false; card.hidden = true; pill.hidden = true; ring.hidden = ring2.hidden = true; lines.textContent = ''; box.remove();
    host.removeAttribute('data-point'); any.busy = false; any.place(); if (!quiet && from && from.isConnected && from !== D.body) from.focus({ preventScroll: true });
  }
  done.addEventListener('click', () => off());
  return {
    on() { words(); begin(1); lines.textContent = ''; tell('Tap any number'); draw(); if (!lines.children.length) tell('Scroll to a number'); },
    at(x, y) { const n = N.at(D, x, y, 14); if (!n) return false; down = true; begin(2); show(n); return true; },
    off, get live() { return live; },
  };
}
