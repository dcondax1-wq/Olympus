/* THE DAY RIBBON (t-planner 2026-12-25): the day on Today is one vertical ribbon he can drag with a thumb. Everything on the day sits on it at
 * its real time; free time is squeezed, so a whole day stays short, and every item keeps a 46 px tap. The part of the day behind him is lit in
 * the accent, a bead marks now, and a pool of light follows the block he is moving.
 *   add     tap free time, type, done (the same words as quick add: "call Joe 20m !1")
 *   move    drag the grip, or hold the block and drag (15 min steps; a repeating event moves this one day only). Without dragging: tap the
 *           grip for buttons, or arrow keys on it.
 *   finish  swipe right (tasks and planned blocks; wcgest.js) or tap the box
 * News, Google and fixed hours are read only and never move. Storage only through planui commit(): every change can be undone. */
import * as C from './plancore.js?v=7';
import { A, h, now, commit, snap, sheet, closeAll, toast, icon, toggleDone, wcCheck, wcBtn, CAT_ICON, catColor, whereOf } from './planui.js?v=9';
import { openItem } from './plancal.js?v=11';

const STEP = 15, MINH = 46, GAP = 4;
export const endOf = (x) => { const s = C.toMin(x.start), e = x.end ? C.toMin(x.end) : s + 30; return e > s ? e : s + 30; };
const calm = () => { try { return document.documentElement.classList.contains('oly-off') || matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return true; } };
/** a long name takes two lines (about 22 letters fit on one beside its box and grip) */
const roomOf = (y) => (y.of > 1 && y.x.title.length > 30 ? 100 : y.of > 1 && y.x.title.length > 20 ? 84 : y.x.title.length > (y.of > 1 ? 9 : 22) ? 64 : MINH);
/* larger letters in the phone's settings (Safari grows the words, not the boxes): the blocks grow with them */
let BIG = 1;
const bigText = () => { const w = document.createElement('div'); w.style.cssText = 'position:absolute;visibility:hidden;width:300px;font:100px/1 sans-serif'; w.textContent = 'M'; document.body.append(w); const k = w.offsetHeight / 100; w.remove(); return Math.max(1, Math.min(2, k || 1)); };
const leastOf = (y) => Math.round(roomOf(y) * BIG);
const canMove = (x) => !x.done && !x.cont && (x.kind === 'event' || x.kind === 'task' || x.kind === 'block');
const keyOf = (x) => `${x.kind}:${x.id || x.title + x.start}${x.cont ? ':cont' : ''}`;   // the rest of last night's shift is its own row
/** the hours of an item: a night shift shows its real end, not midnight */
const hours = (x, s, e) => (x.ends ? `${C.fmtTime(C.toHm(s))} – ${C.fmtTime(x.ends)}` : times(s, e));
export const times = (s, e) => { const a = C.fmtTime(C.toHm(s)), b = C.fmtTime(C.toHm(Math.min(1439, e))); return a.slice(-2) === b.slice(-2) ? `${a.slice(0, -3)} – ${b}` : `${a} – ${b}`; };

/** the hours the ribbon covers: his day (Settings), stretched to every item and to now, whole hours */
export function spanOf(day, T, rows) {
  const W = C.dayWindow(A.st.prefs || {}); let a = W.wake, z = W.sleep;
  if (!(z > a)) { a = 420; z = 1320; }
  for (const x of rows) { const v = C.toMin(x.start); if (v == null || x.bg) continue; a = Math.min(a, v); z = Math.max(z, endOf(x)); }
  if (day === T.day) { a = Math.min(a, T.min); z = Math.max(z, T.min + 1); }
  a = Math.max(0, Math.floor(a / 60) * 60); z = Math.min(1440, Math.ceil(z / 60) * 60);
  return [a, z - a < 240 ? Math.min(1440, a + 240) : z];
}
/** minutes <-> pixels: a rising, piecewise straight scale. need = [[from, to, least px]] is met by stretching only that stretch of the day.
 *  Pure (tests/test_planner_ribbon.py): inv(y(m)) = m for every m. */
export function scaleOf(a, z, busy, need, past) {
  const P = new Set([a, z]);
  for (let m = Math.ceil(a / 60) * 60; m < z; m += 60) P.add(m);
  for (const [s, e] of [...busy, ...need]) { if (s > a && s < z) P.add(s); if (e > a && e < z) P.add(e); }
  if (past > a && past < z) P.add(past);
  const p = [...P].sort((x, y) => x - y), segs = [], last = busy.length ? Math.max(...busy.map((q) => q[1])) : z;   // the free evening after the last block takes the least room
  for (let i = 1; i < p.length; i++) {
    const s = p[i - 1], e = p[i], on = busy.some(([x, y]) => x < e && y > s);
    segs.push({ s, e, px: (e - s) * (on ? 0.6 : e <= past ? 0.12 : s >= last ? 0.2 : 0.32) });
  }
  for (const [s, e, least] of need) {
    const L = segs.filter((g) => g.s >= s && g.e <= e), sum = L.reduce((n, g) => n + g.px, 0);
    if (L.length && sum < least) for (const g of L) g.px *= least / sum;
  }
  let y0 = 0; for (const g of segs) { g.y = y0; y0 += g.px; }
  return {
    height: y0,
    y: (m) => { if (m <= a) return 0; const g = segs.find((k) => m <= k.e); return g ? g.y + ((m - g.s) / (g.e - g.s)) * g.px : y0; },
    inv: (y) => { if (y <= 0) return a; const g = segs.find((k) => y <= k.y + k.px); return g ? g.s + ((y - g.y) / g.px) * (g.e - g.s) : z; },
  };
}

/* ------------------------------------------------------------------ the changes: each one is one undoable commit */
/** put an item at another time (min) or day; returns the key it has afterwards. A repeating event moves for this day only */
function place(x, day, toDay, min) {
  const dur = endOf(x) - C.toMin(x.start), night = !!x.ends, len = night ? C.toMin(x.ends) + 1440 - C.toMin(x.start) : dur;   // a night shift keeps its whole length
  const s = Math.max(0, Math.min(night ? 1439 : 1439 - dur, min)), start = C.toHm(s), end = C.toHm(s + len), T = now();
  if (x.kind === 'event') {
    const e = A.st.events.find((y) => y.id === x.id); if (!e) return '';
    if (e.repeat !== 'none') {
      const n = C.normEvent({ ...e, id: '', repeat: 'none', until: '', ex: [], day: toDay, start, end }); if (!n) return '';
      e.ex.push(day); A.st.events.push(n); return 'event:' + n.id;
    }
    e.day = toDay; e.start = start; if (e.end) e.end = end;
    return keyOf(x);
  }
  const t = A.tasks.find((y) => y.id === x.id); if (!t) return '';
  if (x.kind === 'task') { t.due = toDay; t.time = start; } else { t.block = { day: toDay, start, end }; if (t.due === day) t.due = toDay; else if (toDay !== day && t.status === 'today') { t.status = ''; t.due = toDay; } }
  C.hist(t, 'moved', `${toDay} ${start}`, T.ms);
  return keyOf(x);
}
function moveTo(x, day, toDay, min) {
  const u = snap(), rep = x.kind === 'event' && (A.st.events.find((e) => e.id === x.id) || {}).repeat !== 'none', k = place(x, day, toDay, min);
  if (!k) { toast('That item is gone'); A.render(); return ''; }
  commit(`Moved to ${toDay === day ? '' : C.dayWordLc(toDay, now().day) + ' '}${C.fmtTime(C.toHm(min))}${rep ? ' (this day only)' : ''}`, u);
  return k;
}
/** one tap: the next free gap of the day that fits the task */
export function placeNext(id, day) {
  const t = A.tasks.find((x) => x.id === id), T = now(); if (!t) return;
  const len = t.est || A.st.prefs.defEst || 30, W = C.dayWindow(A.st.prefs), from = day === T.day ? Math.max(W.wake, Math.ceil(T.min / STEP) * STEP) : W.wake;
  const fit = (z) => C.freeSlots(C.busyOn(day, A.st, A.tasks, { skip: new Set([id]) }), from, z).map(([a, b]) => [Math.ceil(a / STEP) * STEP, b]).find(([a, b]) => b - a >= len);
  const g = fit(W.sleep) || fit(1439);
  if (!g) { toast(`No free ${C.fmtDur(len)} left on this day`); return; }
  const u = snap(); C.applyBlocks(A.tasks, [{ id, day, start: C.toHm(g[0]), end: C.toHm(g[0] + len) }], T.ms);
  commit(`On your day at ${C.fmtTime(C.toHm(g[0]))}`, u);
}
/** the same move without dragging */
function moveSheet(x, day) {
  const s = C.toMin(x.start), dur = endOf(x) - s, go = (d, m) => { closeAll(); const k = moveTo(x, day, d, Math.max(0, Math.min(1439 - dur, m))); focusGrip(k); };
  sheet('Move', (b) => {
    b.appendChild(h('p', { class: 'lead', text: `${x.title}, ${times(s, s + dur)}` }));
    b.appendChild(h('div', { class: 'rb-mv' }, [['15 min earlier', -15], ['15 min later', 15], ['1 hour earlier', -60], ['1 hour later', 60]].map(([l, d]) => wcBtn(l, () => go(day, s + d), 'soft')),
      wcBtn('Next day', () => go(C.addDays(day, 1), s), 'soft'), wcBtn('Open it', () => { closeAll(); openItem(x); }, 'soft')));
  });
}
const byKey = (k) => (k ? [...document.querySelectorAll('.rb-it')].find((e) => e.dataset.key === k) : null);
function focusGrip(k) { const e = byKey(k), g = e && e.querySelector('.rb-grip'); if (g) g.focus({ preventScroll: true }); }

/* ------------------------------------------------------------------ the ribbon */
const VISIT = { drawn: false };
export function ribbon(day, T, rows) {
  BIG = bigText(); document.documentElement.toggleAttribute('data-big', BIG > 1.1);
  const isT = day === T.day, bg = rows.filter((x) => x.bg), fg = rows.filter((x) => !x.bg).map((x) => ({ x, s: C.toMin(x.start), e: Math.min(1440, endOf(x)) }));
  const [a, z] = spanOf(day, T, rows), past = isT ? T.min : day < T.day ? z : a;
  /* side by side only when two things really overlap */
  const lanes = [];
  fg.forEach((y) => { let k = lanes.findIndex((end) => end <= y.s); if (k < 0) { k = lanes.length; lanes.push(0); } lanes[k] = y.e; y.lane = k; });
  fg.forEach((y) => { y.of = 1 + Math.max(...fg.filter((q) => q.s < y.e && q.e > y.s).map((q) => q.lane)); });
  /* the free gaps still ahead (from now, today) */
  const free = day < T.day ? [] : C.freeSlots([...fg.map((y) => ({ s: y.s, e: y.e })), ...bg.map((x) => ({ s: C.toMin(x.start), e: endOf(x) }))], Math.max(a, isT ? T.min : a), z).filter(([p, q]) => q - p >= 45);   // a shorter gap shows as a gap; the + adds there too
  /* a short item beside a long one may reach down into its own empty lane; it stretches the day only when something follows close by */
  const reach = (y) => { const next = fg.filter((q) => q !== y && q.s >= y.e && (q.lane === y.lane || q.of === 1)).map((q) => q.s), over = fg.filter((q) => q !== y && q.s < y.e && q.e > y.s).map((q) => q.e); return y.of > 1 ? Math.min(Math.max(y.e, ...over), ...next) : y.e; };
  const bgs = bg.map((x) => ({ x, s: Math.max(a, C.toMin(x.start)), e: Math.min(z, endOf(x)) })).filter((y) => y.e > y.s);
  const S = scaleOf(a, z, fg.map((y) => [y.s, y.e]), [...fg.map((y) => [y.s, reach(y), leastOf(y) + GAP]), ...free.map(([p, q]) => [p, q, MINH * BIG + GAP]), ...bgs.map((y) => [y.s, y.e, 34 * BIG])], past);

  const ol = h('ol', { class: 'wc-rb', 'aria-label': 'The day in order' });
  ol.style.height = Math.ceil(S.height) + 'px';
  const at = (e, y, hh) => { e.style.top = y.toFixed(1) + 'px'; if (hh != null) e.style.height = hh.toFixed(1) + 'px'; return e; };
  /* the ribbon itself: glass, the day so far lit, the bead at now, the pool of light for a move */
  const spine = h('li', { class: 'rb-spine', 'aria-hidden': 'true' }, h('i', { class: 'rb-lit' }), h('i', { class: 'rb-pool' }));
  spine.firstChild.style.height = S.y(past).toFixed(1) + 'px';
  if (!VISIT.drawn && !calm()) { VISIT.drawn = true; ol.classList.add('draw'); setTimeout(() => ol.classList.remove('draw'), 1300); }
  ol.appendChild(spine);
  let lastY = -99; const ny = isT ? S.y(T.min) : -99;
  for (let m = a; m <= z; m += 60) {
    const y = S.y(m); if (y - lastY < 22 * BIG || Math.abs(y - ny) < 22 * BIG) continue; lastY = y;
    ol.appendChild(at(h('li', { class: 'rb-h', 'aria-hidden': 'true', text: m === 1440 ? '12 AM' : C.fmtTime(C.toHm(m)).replace(':00', '') }), y));
  }
  for (const y of bgs) ol.appendChild(at(h('li', { class: 'rb-bg' }, h('button', { type: 'button', onclick: () => openItem(y.x), 'aria-label': `${y.x.title}, fixed, ${times(y.s, y.e)}` }, h('span', { text: y.x.title }))), S.y(y.s), S.y(y.e) - S.y(y.s) - 2));

  const list = [...fg.map((y) => ({ t: y.s, y })), ...free.map((g) => ({ t: g[0], g }))]; if (isT) list.push({ t: T.min, now: true });
  list.sort((p, q) => p.t - q.t);
  for (const it of list) {
    if (it.now) { ol.appendChild(at(h('li', { class: 'rb-now', 'aria-label': 'Now ' + C.fmtTime(C.toHm(T.min)) }, h('span', { text: C.fmtTime(C.toHm(T.min)).slice(0, -3) }), h('i')), ny)); continue; }
    if (it.g) {
      const [p, q] = it.g, top = S.y(p);
      const b = h('button', { type: 'button', 'aria-label': `Free for ${C.fmtDurS(q - p)} from ${C.fmtTime(C.toHm(p))}: add something`, onclick: (e) => {
        const first = Math.ceil(p / STEP) * STEP, r = ol.getBoundingClientRect(), m = e.detail ? Math.floor(S.inv(e.clientY - r.top) / 30) * 30 : first;
        compose(ol, S, day, Math.max(first, Math.min(q - STEP, m)));
      } }, icon('plus'), h('span', { text: `Free for ${C.fmtDurS(q - p)}` }));
      ol.appendChild(at(h('li', { class: 'rb-free' }, b), top, S.y(q) - top - GAP)); continue;
    }
    ol.appendChild(item(it.y, day, T, S, at));
  }
  ol._rb = { S, day, a, z };
  return ol;
}
function item(y, day, T, S, at) {
  const { x, s, e } = y, isT = day === T.day, cur = isT && s <= T.min && e > T.min && !x.done, over = !cur && (day < T.day || (isT && e <= T.min)), task = x.kind === 'task' || x.kind === 'block';
  const mv = canMove(x), w = whereOf(x), narrow = y.of > 1;
  const word = x.done ? 'Done' : cur ? 'Now' : x.missed ? 'Missed' : x.kind === 'task' || x.kind === 'block' ? '' : x.kind === 'event' && w.icon !== 'pin' && w.icon !== 'video' ? '' : x.kind === 'k7' ? 'PC report' : w.text;
  const li = at(h('li', { class: 'rb-it' + (task ? ' tk' : '') + (cur ? ' cur' : '') + (over ? ' past' : '') + (x.done ? ' done' : '') + (x.missed ? ' missed' : '') + (narrow ? ' nar' : '') + (y.of > 2 ? ' tri' : '') + (roomOf(y) > 84 ? ' four' : roomOf(y) > 64 ? ' three' : roomOf(y) > MINH ? ' two' : '') + (mv ? ' mv' : ''), 'data-key': keyOf(x), 'data-id': task ? x.id : null },
    h('span', { class: 'rb-under', 'aria-hidden': 'true' }),
    h('div', { class: 'rb-card' },
      task && !narrow ? wcCheck(x.done, (x.done ? 'Mark not done: ' : 'Done: ') + x.title, () => toggleDone(x.id)) : narrow ? null : h('span', { class: 'rb-ic', 'aria-hidden': 'true' }, icon(CAT_ICON[x.kind === 'econ' ? 'economic' : x.cal] || 'calendar')),
      h('button', { type: 'button', class: 'main', onclick: () => openItem(x), 'aria-label': `${x.title}, ${hours(x, s, e)}${word ? ', ' + word : ''}` },
        h('b', { text: x.title }), h('span', { class: 'wc-meta' }, h('span', { class: 'nw', text: x.kind === 'econ' ? C.fmtTime(x.start) : narrow ? C.fmtTime(C.toHm(s)) : hours(x, s, e) }), word && !narrow ? h('span', { class: 'wd', text: word }) : null)),
      mv ? h('button', { type: 'button', class: 'rb-grip', 'aria-label': `Move ${x.title}: drag, or press for choices`, title: 'Drag to move', onclick: () => moveSheet(x, day),
        onkeydown: (ev) => { const d = ev.key === 'ArrowUp' ? -STEP : ev.key === 'ArrowDown' ? STEP : 0; if (!d) return; ev.preventDefault(); const m = s + d; if (m < 0 || m + (e - s) > 1439) return; focusGrip(moveTo(x, day, day, m)); } }, h('i'), h('i'), h('i')) : null)),
  S.y(s), Math.max(leastOf(y), S.y(e) - S.y(s) - GAP));
  li.style.setProperty('--cat', x.kind === 'econ' ? 'var(--c-economic)' : x.kind === 'k7' ? 'var(--c-deadlines)' : catColor(x));
  if (narrow) { li.style.setProperty('--ln', String(y.lane)); li.style.setProperty('--of', String(y.of)); }
  li._rb = { x, s, e };
  return li;
}

/* ------------------------------------------------------------------ add: a line opens right where he tapped */
/** words -> a task on this day at this minute (his own time, day or length in the words wins); est = its length when he gives none. false = no words left */
export function addAt(text, day, min, est) {
  const T = now(), p = C.parseQuick(text, day, day === T.day ? T.min : 0, { status: '' }); if (!p.text) return false;
  if (p.project) { p.tags.push(String(p.project).slice(0, 24)); p.project = ''; }
  if (!p.due) p.due = day; if (!p.time) p.time = C.toHm(min); if (!p.est && est) p.est = est; if (p.status !== 'waiting') p.status = '';
  const t = C.makeTask(p, T.ms); if (!t) return false;
  const u = snap(); A.tasks.push(t); commit(`Added at ${C.fmtTime(t.time)}${t.due === day ? '' : ' · ' + C.dayWord(t.due, T.day)}`, u); return true;
}
function compose(ol, S, day, min) {
  const old = ol.querySelector('.rb-new'); if (old) old.remove();
  const at = C.fmtTime(C.toHm(min)), inp = h('input', { type: 'text', maxlength: '300', placeholder: `What at ${at}?`, 'aria-label': `Add at ${at}`, enterkeyhint: 'done', autocomplete: 'off' });
  const drop = () => setTimeout(() => { if (li.isConnected && !inp.value.trim() && document.activeElement !== inp) li.remove(); }, 180);
  inp.addEventListener('blur', drop); inp.addEventListener('keydown', (e) => { if (e.key === 'Escape') li.remove(); });
  const add = (e) => { e.preventDefault(); if (!inp.value.trim()) { inp.focus(); return; } inp.blur(); if (!addAt(inp.value, day, min)) inp.focus(); };
  const li = h('li', { class: 'rb-new' }, h('form', { onsubmit: add, autocomplete: 'off' }, inp, h('button', { type: 'submit', class: 'go', 'aria-label': 'Add' }, icon('check'))));
  li.style.top = Math.min(S.y(min), S.height - MINH - 4).toFixed(1) + 'px';
  /* the line sits in the upper half of the screen before the keyboard comes up */
  ol.appendChild(li); const at0 = li.getBoundingClientRect().top; if (at0 > innerHeight * 0.45) window.scrollBy({ top: at0 - innerHeight * 0.35, behavior: 'instant' });
  inp.focus({ preventScroll: true });
}

/* ------------------------------------------------------------------ the drag (wcgest.js decides when it starts) */
export function dragStart(li, ev) {
  const ol = li.parentElement, R = ol && ol._rb, I = li._rb; if (!R || !I || !canMove(I.x)) return null;
  const { S, day, a, z } = R, dur = I.e - I.s, top0 = parseFloat(li.style.top), hh = li.offsetHeight, card = li.querySelector('.rb-card'), soft = !calm();
  const land = h('li', { class: 'rb-land', 'aria-hidden': 'true' }, h('span')), pool = ol.querySelector('.rb-pool');
  ol.appendChild(land); ol.classList.add('moving'); li.classList.add('lift'); document.documentElement.classList.add('wc-dragging');
  const D = { y: ev.clientY, page: ev.clientY + window.scrollY, min: I.s, vy: 0, lastY: ev.clientY, on: true, raf: 0 };
  A.drag = D;
  const when = I.x.kind === 'econ' ? null : li.querySelector('.nw'), said = when && when.textContent;
  const lo = a, hi = Math.max(a, Math.min(z, 1439) - dur);
  const paint = () => {
    const off = D.y + window.scrollY - D.page, y = Math.max(-10, Math.min(S.height - hh + 10, top0 + off));
    const m = off === 0 ? I.s : Math.max(lo, Math.min(hi, Math.round(S.inv(y) / STEP) * STEP));
    D.min = m;
    li.style.transform = `translate3d(0, ${(y - top0).toFixed(1)}px, 0)`;
    if (soft) { D.vy = D.vy * 0.82 + (D.y - D.lastY) * 0.18; D.lastY = D.y; card.style.transform = `perspective(620px) rotateX(${Math.max(-9, Math.min(9, -D.vy * 1.6)).toFixed(2)}deg) scale(1.025)`; }
    const ly = S.y(m); land.style.transform = `translate3d(0, ${ly.toFixed(1)}px, 0)`; land.style.height = Math.max(MINH, S.y(m + dur) - ly - GAP).toFixed(1) + 'px';
    if (m !== D.told) { D.told = m; land.firstChild.textContent = C.fmtTime(C.toHm(m)); if (when) when.textContent = times(m, m + dur); }
    pool.style.transform = `translate3d(0, ${(ly - 40).toFixed(1)}px, 0)`;
  };
  const bar = document.querySelector('.tabbar'), low = () => (bar ? bar.getBoundingClientRect().top : innerHeight);
  const loop = () => {
    if (!D.on) return;
    /* near an edge the page follows the thumb */
    const up = 96 - D.y, dn = D.y - (low() - 96), v = up > 0 ? -Math.min(14, up / 5) : dn > 0 ? Math.min(14, dn / 5) : 0;
    if (v) window.scrollBy({ top: v, behavior: 'instant' });
    paint(); D.raf = requestAnimationFrame(loop);
  };
  loop();
  const stop = () => { D.on = false; cancelAnimationFrame(D.raf); land.remove(); ol.classList.remove('moving'); document.documentElement.classList.remove('wc-dragging'); A.drag = null; };
  const settle = (el, dy) => { if (el && soft && Math.abs(dy) > 1 && el.animate) el.animate([{ transform: `translateY(${dy}px)` }, { transform: 'none' }], { duration: 240, easing: 'cubic-bezier(.2,.8,.2,1)' }); };
  const back = () => { if (when) when.textContent = said; const dy = li.getBoundingClientRect().top - ol.getBoundingClientRect().top - top0; li.classList.remove('lift'); li.style.transform = ''; card.style.transform = ''; if (D.late) A.render(); else settle(li, dy); };
  return {
    move: (e) => { D.y = e.clientY; },
    cancel: () => { stop(); back(); },
    end: () => {
      paint(); const y = li.getBoundingClientRect().top; stop();
      if (D.min === I.s) { back(); return; }
      const el = byKey(moveTo(I.x, day, day, D.min)); if (el) settle(el, y - el.getBoundingClientRect().top);
    },
  };
}
