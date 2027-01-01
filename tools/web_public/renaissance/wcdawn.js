/* THE DAWN HORIZON, the hero of Today (h-planner 2026-12-25; docs/HOME_WAVE_1225.md): the Planner film's last picture, still alive.
 *   the picture   a whole day over that planet, rendered by tools/films/intros/dawnday.py: 193 frames, midnight to midnight, in
 *                 assets/hs-planner-day.mp4 (never played, only wound to a time) over a sharp still of the nearest hour (hs-planner-00..24.webp)
 *   live over it  the 24 hour marks, his blocks lit on them, the time now, the beam of the hour he picks (canvas, stage(): drawn when something changed)
 *   its own life  stars, air, rays, turning ground (planner-life.js, under the marks; not with his word "still")
 *   drag          along the horizon: the sun goes with the thumb, the words say what is there; let go on a free hour = plan it (slotCard)
 *   slotCard      the one next thing: the next free block and the task that fits it best, one tap fills it
 * Storage only through planui commit(): the same task fields the ribbon writes, every change can be undone. */
import * as C from './plancore.js?v=7';
import { A, h, now, commit, snap, toast, icon, clear } from './planui.js?v=9';
import { openItem } from './plancal.js?v=11';
import { addAt, endOf, times } from './wcribbon.js?v=5';

/* the camera of dawnday.py (print them there when it changes) */
const LIMB = -19.6467 * Math.PI / 180, PITCH = -18.2893 * Math.PI / 180, TANX = 0.18777, EDGE_V = -0.023697, STEP_AZ = 0.8 * Math.PI / 180;
const PIC_W = 402, PIC_H = 660, EDGE_UP = 112, FRAMES = 193, FPS = 30;
const SNAP = 30, V = '1';
/* 700 px and wider (planner-wide.css): the same lens across the whole window (dawnwide.sh). There the edge stands a fixed height over the hero's foot and
   the marks keep a hand's size, so a wide window gets a wider day, not a bigger one. planner-wide.css .hs-view repeats footOf() */
const BIG = window.matchMedia ? matchMedia('(min-width: 700px)') : { matches: false };
const footOf = (w) => (BIG.matches ? 132 + w * .02 : EDGE_UP * w / PIC_W), zOf = (w) => (BIG.matches ? Math.min(1.7, 1.15 + w / 5000) : w / PIC_W), pic = () => 'assets/hs-planner-' + (BIG.matches ? 'wide-' : '');
const $ = (id) => document.getElementById(id);
const root = document.documentElement;
const calm = () => { try { return root.classList.contains('oly-off') || matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return true; } };
const at = (m) => C.fmtTime(C.toHm(Math.min(1439, Math.max(0, m))));
const till = (m) => (m >= 1439 ? 'midnight' : at(m));
const short = (m) => at(m).replace(':00', '');

/** where the planet's edge is at minute m of the day (up = degrees over it), in points of a hero w wide and hh high */
export function edge(m, w, hh, up) {
  const a = (m / 60 - 11.5) * STEP_AZ, e = LIMB + (up || 0) * Math.PI / 180, x = Math.cos(e) * Math.sin(a), y = Math.sin(e), z = Math.cos(e) * Math.cos(a);
  const d = y * Math.sin(PITCH) + z * Math.cos(PITCH), v = (y * Math.cos(PITCH) - z * Math.sin(PITCH)) / d - EDGE_V, s = w / (2 * TANX);
  return [w / 2 + (x / d) * s, hh - footOf(w) - v * s];
}
/** the minute under a finger at x: the inverse of edge() along the horizon */
export function minuteAt(x, w) {
  let a = -60, z = 1500; for (let i = 0; i < 24; i++) { const m = (a + z) / 2; if (edge(m, w, 0)[0] < x) a = m; else z = m; } return (a + z) / 2;
}

/* ------------------------------------------------------------------ what is free, what is there */
const S = { day: '', T: null, rows: [], marks: [], pick: null, scrub: null, sun: 720, goal: 720, view: null, still: null, vid: null, ready: false, say: '', came: false, life: null };
const rowsOf = (list) => list.filter((x) => x.kind !== 'market' && x.kind !== 'econ' && x.kind !== 'k7').map((x) => ({ x, s: C.toMin(x.start), e: Math.min(1440, endOf(x)) }));
const isPast = (day, m, T) => day < T.day || (day === T.day && m < T.min);
/** the free gap around minute m: [from, to] | null */
function gapAt(day, m, T) {
  const lo = day === T.day ? Math.ceil((T.min + 1) / 15) * 15 : 0;
  return C.freeSlots(C.busyOn(day, A.st, A.tasks), lo, 1440).find(([a, b]) => m < b && m + SNAP > a && b - a >= 15) || null;
}
function pickAt(day, m, T) {
  m = Math.max(0, Math.min(1440 - SNAP, Math.floor(m / SNAP) * SNAP));
  const on = S.rows.find((y) => !y.x.done && m < y.e && m + SNAP > y.s); if (on) return { day, s: on.s, e: on.e, x: on.x };
  if (isPast(day, m + SNAP - 1, T)) return { day, s: m, e: m + SNAP, past: true };
  const g = gapAt(day, m, T); if (!g) return { day, s: m, e: m + SNAP, past: true };
  const s = Math.max(m, g[0]); return { day, s, e: Math.min(s + 60, g[1]), to: g[1] };
}
/** the next free block of his day (30 min or more), today, else tomorrow */
function nextFree(day, T) {
  const W = C.dayWindow(A.st.prefs || {});
  for (const d of day === T.day ? [day, C.addDays(day, 1)] : [day]) {
    const from = d === T.day ? Math.max(W.wake, Math.ceil((T.min + 1) / 15) * 15) : W.wake;
    const g = C.freeSlots(C.busyOn(d, A.st, A.tasks), from, W.sleep).find(([a, b]) => b - a >= 30);
    if (g) return { day: d, s: g[0], e: Math.min(g[0] + 60, g[1]), to: g[1] };
  }
  return null;
}
const lenOf = (t) => t.est || (A.st.prefs && A.st.prefs.defEst) || 30;
/** his open tasks without a time that fit the slot, the most pressing first */
function fits(slot, T) {
  const L = C.lists(A.tasks, T.day), M = C.byIdMap(A.tasks), late = new Set(C.missedBlocks(A.tasks, T.day, T.min).map((t) => t.id)), seen = new Set();
  const on = slot.day === T.day ? [] : A.tasks.filter((t) => t.due === slot.day || t.top === slot.day);
  const ok = (t) => !seen.has(t.id) && seen.add(t.id) && !t.done && !t.time && (!t.block || late.has(t.id)) && t.status !== 'waiting' && t.status !== 'someday' && !C.blockers(t, M).length && lenOf(t) <= slot.to - slot.s;
  const sort = (l) => l.filter(ok).sort((a, b) => C.score(b, T.day) - C.score(a, T.day) || a.created - b.created);
  /* the same order the page gives: his focus and top 3, then what it suggests for them, then the rest */
  const pg = C.validDay(A.day || '') ? A.day : T.day, f = C.dayFocusOf(A.st, pg).toLowerCase(), g = C.suggestFocus(A.st, A.tasks, pg, ''), want = [...A.tasks.filter((t) => f && t.text.toLowerCase() === f).map((t) => t.id), ...C.dayTop3(A.st, A.tasks, pg).map((x) => x.task), ...(g && !f ? [g.task] : []), ...C.top3(A.tasks, pg).suggested.map((s) => s.t.id)];
  return [...want.map((id) => id && M.get(id)).filter((t) => t && ok(t)), ...sort([...L.overdue, ...L.today, ...on]), ...sort([...L.tomorrow, ...L.anytime])];
}
/** the shops are open: a weekday, 9 AM to 5 PM New York time for the whole hour, no US holiday (the federal ones and the day after Thanksgiving) */
export function shopsOpen(day, min, len) {
  const [y, m, d] = day.split('-').map(Number), P = {};
  for (const p of new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric' }).formatToParts(new Date(y, m - 1, d, 0, min))) P[p.type] = Number(p.value);
  const t = P.hour * 60 + P.minute, on = (a, b, c) => new Date(Date.UTC(a, b - 1, c)), wd = on(P.year, P.month, P.day).getUTCDay(), nth = Math.ceil(P.day / 7);
  if (wd === 0 || wd === 6 || t < 540 || t + len > 1020) return false;
  const last = P.day + 7 > on(P.year, P.month + 1, 0).getUTCDate();
  /* a holiday on a fixed date: the day itself, the Friday before a Saturday, the Monday after a Sunday */
  for (const [a, b] of [[1, 1], [6, 19], [7, 4], [11, 11], [12, 25]]) for (const yy of [P.year, P.year + 1]) { const x = on(yy, a, b), k = x.getUTCDay(); x.setUTCDate(b + (k === 6 ? -1 : k === 0 ? 1 : 0)); if (x.getTime() === on(P.year, P.month, P.day).getTime()) return false; }
  if (wd === 1 && ((P.month === 1 && nth === 3) || (P.month === 2 && nth === 3) || (P.month === 5 && last) || (P.month === 9 && nth === 1) || (P.month === 10 && nth === 2))) return false;
  return !(P.month === 11 && ((wd === 4 && nth === 4) || (wd === 5 && Math.ceil((P.day - 1) / 7) === 4)));
}
/** nothing of his own fits: the agency bot's real list (agency_bot.json queue), each once a day. Calls while the shops are open, else its desk half:
 *  the drafts still waiting for his OK */
function offer(slot) {
  const T = now(), Q = A.agency || [], n = Math.min(10, Q.filter((x) => x.channel === 'call').length), k = Q.filter((x) => x.stage === 'drafted' && !x.said).length, room = slot.to - slot.s;
  const had = (re) => A.tasks.some((t) => re.test(t.text) && (t.due === slot.day || (t.block && t.block.day === slot.day) || (t.doneAt && C.dayOf(new Date(t.doneAt)) === T.day)));
  if (n >= 3 && room >= 60 && shopsOpen(slot.day, slot.s, 60) && !had(/^Call \d+ agency leads$/)) return { text: `Call ${n} agency leads`, est: 60 };
  return k >= 3 && room >= 30 && !had(/^Approve \d+ agency drafts$/) ? { text: `Approve ${k} agency drafts`, est: 30 } : null;
}
/** t = one of his tasks, or an offer that becomes one */
function put(t, slot) {
  const T = now(), u = snap();
  if (!t.id) { t = C.makeTask({ text: t.text, est: t.est, due: slot.day }, T.ms); if (!t) return; A.tasks.push(t); }
  const end = slot.s + lenOf(t);
  C.applyBlocks(A.tasks, [{ id: t.id, day: slot.day, start: C.toHm(slot.s), end: C.toHm(Math.min(1439, end)) }], T.ms);
  if (slot.day > T.day) { if (t.due && t.due < slot.day) t.due = slot.day; else if (t.status === 'today') { t.status = ''; t.due = slot.day; } }
  S.pick = null; commit(`${t.text.length > 28 ? t.text.slice(0, 27) + '…' : t.text}: ${slot.day === T.day ? '' : C.dayWordLc(slot.day, T.day) + ' '}${at(slot.s)}`, u);
}

/* ------------------------------------------------------------------ the one next thing, under the horizon */
/** the task the card over the page offers right now ('' = none): the lists under it need not say it again */
export function offered(day, T) { const s = S.pick && S.pick.day === day ? null : nextFree(day, T), t = s && fits(s, T)[0]; return (t && t.id) || ''; }
export function slotCard(day, T) {
  const p = S.pick && S.pick.day === day ? S.pick : null, slot = p || nextFree(day, T);
  const box = (tone, ...kids) => h('div', { class: 'hs-next dw-slot' + (p ? ' open' : ''), id: 'wcSlot', 'data-tone': tone || null, role: 'group', 'aria-label': 'Plan an hour' }, kids);
  const word = (s) => (s.day === T.day ? '' : C.dayWord(s.day, T.day) + ' ') + times(s.s, s.e);
  const x = (l) => h('button', { type: 'button', class: 'dw-x', 'aria-label': l, title: l, onclick: () => { S.pick = null; A.render(); } }, icon('x'));
  if (!slot) return box('calm', h('p', {}, h('b', { text: 'No free half hour left' }), h('span', { text: 'Move or finish something below to open one.' })));
  if (slot.x) return box('calm', h('p', {}, h('b', { text: slot.x.title }), h('span', { text: times(slot.s, slot.e) })), h('span', { class: 'dw-two' }, h('button', { type: 'button', class: 'hs-btn', onclick: () => openItem(slot.x) }, 'Open'), x('Close')));
  const F = fits(slot, T), top = F[0], call = !F.length && offer(slot);
  const open = () => { S.pick = { ...slot, day }; if (slot.day !== day) { A.day = slot.day; S.pick.day = slot.day; } A.render(); const i = $('dwNew'); if (i) i.focus({ preventScroll: true }); };
  if (!p) {
    const free = `Free ${slot.day === T.day ? '' : C.dayWordLc(slot.day, T.day) + ' '}at ${at(slot.s)}`, line = top ? `${top.text}, ${C.fmtDur(lenOf(top))}` : call ? `${call.text}, ${C.fmtDur(call.est)}` : '';
    return line
      ? box('', h('button', { type: 'button', class: 'dw-main', onclick: open, 'aria-label': `${free}. Do: ${line}. Choose something else` }, h('b', { text: free }), h('span', { text: 'Do: ' + line })),
        h('button', { type: 'button', class: 'dw-go', onclick: () => put(top || call, slot), 'aria-label': `Book ${(top || call).text} at ${at(slot.s)}` }, 'Book it'))
      : box('', h('button', { type: 'button', class: 'dw-main', onclick: open, 'aria-label': `${free}. What goes there?` }, h('b', { text: free }), h('span', { text: 'What goes there?' })), h('button', { type: 'button', class: 'dw-go', onclick: open }, 'Plan it'));
  }
  const inp = h('input', { type: 'text', id: 'dwNew', maxlength: '300', placeholder: `What at ${at(slot.s)}?`, 'aria-label': `Add at ${at(slot.s)}`, enterkeyhint: 'done', autocomplete: 'off' });
  return box('', h('p', {}, h('b', { text: word(slot) }), h('span', { text: slot.to > slot.e ? `Free until ${till(slot.to)}` : 'Free' })), x('Not now'),
    h('form', { autocomplete: 'off', onsubmit: (e) => { e.preventDefault(); if (!inp.value.trim()) { inp.focus(); return; } S.pick = null; if (!addAt(inp.value, slot.day, slot.s, slot.e - slot.s)) { S.pick = slot; inp.focus(); } } }, inp, h('button', { type: 'submit', class: 'dw-go', 'aria-label': `Add at ${at(slot.s)}` }, 'Add')),
    F.length ? h('div', { class: 'dw-fit', role: 'group', 'aria-label': 'Or one of your tasks' }, F.slice(0, 6).map((t) => h('button', { type: 'button', onclick: () => put(t, slot), 'aria-label': `Put ${t.text} at ${at(slot.s)}` }, h('span', { text: t.text }), h('small', { text: C.fmtDurS(lenOf(t)) })))) : null);
}

/* ------------------------------------------------------------------ the picture: a still of the hour, then the whole day wound to the minute */
const nameOf = (m) => String(Math.max(0, Math.min(24, Math.round(m / 60)))).padStart(2, '0');
function wind() {
  const v = S.vid; if (!v || !S.ready || v.seeking) return;
  const t = (Math.round(Math.max(0, Math.min(1440, S.sun)) / 7.5) + 0.5) / FPS;
  if (Math.abs(v.currentTime - t) > 0.4 / FPS) { try { v.currentTime = t; } catch (e) { /* the still stays */ } } else if (v.style.opacity !== '1') v.style.opacity = '1';
}
function film() {
  if (S.vid || calm()) return;
  const v = S.vid = h('video', { 'aria-hidden': 'true', tabindex: '-1', preload: 'auto' });
  v.muted = true; v.playsInline = true; v.setAttribute('muted', ''); v.setAttribute('playsinline', ''); v.style.opacity = '0';
  const go = () => { S.ready = true; v.pause(); wind(); };
  v.addEventListener('loadeddata', go); v.addEventListener('seeked', wind);
  v.addEventListener('error', () => { v.remove(); S.vid = null; S.ready = false; });
  S.still.after(v);
  /* the whole file first (1.7 MB): a phone can wind it to any minute without asking the network, also from the app's own cache */
  fetch(`${pic()}day.mp4?v=${V}`).then((r) => { if (!r.ok) throw new Error('film'); return r.blob(); }).then((b) => {
    v.src = URL.createObjectURL(b.type === 'video/mp4' ? b : new Blob([b], { type: 'video/mp4' })); v.load();
    /* an iPhone loads a paused film only after it was asked to play once */
    const p = v.play(); if (p && p.catch) p.then(go, () => { /* low power: winding works once the data is in, else the still stays */ });
  }).catch(() => { v.remove(); S.vid = null; });
}
function still(m) {
  const n = nameOf(m), src = `${pic()}${n}.webp?v=${V}`; if (!S.still || S.still.dataset.n === n) return;
  S.still.dataset.n = n; S.still.src = src;
}
const colours = {};
function catHex(x) {
  const k = x.kind === 'fixed' ? 'fixed' : x.color || x.cal || 'appointments';
  if (!colours[k]) { colours[k] = ({ business: '#8FB4FF', work: '#6FB6FF', personal: '#6FE3A1', fitness: '#5FD0F2', focus: '#B9CCFF', research: '#A9D6FF', meetings: '#86C2FF', fixed: '#A7B2C4', sleep: '#7F8BA0', breaks: '#A7B2C4', travel: '#A7B2C4', trading: '#E8EEF8', sage: '#6FE3A1', rose: '#FF9AA2' })[k] || '#8CC4FF'; }
  return colours[k];
}
/** the life of the picture: its own file, loaded after the page stands; without it everything here works as before */
function lively() {
  if (calm()) return;
  const box = (el) => { const r = document.createRange(); r.selectNodeContents(el); const a = r.getBoundingClientRect(), b = $('wcDawn').getBoundingClientRect(); return { x: a.left - b.left, y: a.top - b.top, w: a.width, h: a.height, low: !!el.closest('#dwDays') }; };
  const words = () => [...document.querySelectorAll('#dwSay :is(.hs-k, .hs-line, .hs-sub), .wc-head :is(h1, .wc-sub, button), #wcNav a, #dwDays button, #wcAdd')].map(box);
  import('./planner-life.js?v=1').then((L) => { S.life = L.life({ view: $('dwView'), over: S.view.canvas, edge, footOf, minuteAt, mark, bead, hours: (w) => edge(0, w, 0)[1] - edge(690, w, 0)[1] + 29 * zOf(w), wide: () => BIG.matches, state: () => S, words }); }).catch(() => { /* the picture stays as it is */ });
}
/** the canvas of the hours, at the phone's sharpness (3x at most). It is drawn when something in it changed, and frame by frame only while the sun travels */
function stage(el) {
  const c = h('canvas', { 'aria-hidden': 'true' }), x = c.getContext('2d'); let w = 0, hh = 0, raf = 0, last = 0, seen = true; el.appendChild(c);
  const size = () => { const r = el.getBoundingClientRect(), d = Math.min(3, window.devicePixelRatio || 1); w = r.width; hh = r.height; c.width = Math.round(w * d); c.height = Math.round(hh * d); x.setTransform(d, 0, 0, d, 0, 0); };
  const paint = (dt) => { if (!w) return; x.clearRect(0, 0, w, hh); try { draw(x, w, hh, dt); } catch (e) { /* the picture stays */ } };
  const step = (n) => { raf = 0; const dt = Math.min(.05, (n - last) / 1000 || 0); last = n; paint(dt); go(); };
  const go = () => { if (!raf && seen && Math.abs(S.goal - S.sun) > .5 && !calm() && !(window.HS && window.HS.held())) raf = requestAnimationFrame(step); };
  const redraw = () => { paint(0); go(); };
  size();
  try { new IntersectionObserver((e) => { seen = e[e.length - 1].isIntersecting; go(); }).observe(el); new ResizeObserver(() => { size(); redraw(); }).observe(el); new MutationObserver(go).observe(root, { attributes: true, attributeFilter: ['class'] }); } catch (e) { /* drawn on every change all the same */ }
  document.addEventListener('visibilitychange', go); window.addEventListener('pageshow', redraw); if (document.fonts && document.fonts.addEventListener) document.fonts.addEventListener('loadingdone', redraw);
  return { redraw, canvas: c };
}
/** the mark of hour i: where it stands on the edge, how long and how wide it is */
function mark(i, w, hh) {
  const m = i * 60, z = zOf(w), on = S.rows.some((y) => !y.x.bg && m >= y.s - 1 && m < y.e), big = i % 6 === 0, [x, y] = edge(m, w, hh, .04); return { m, x, y, len: ((big ? 32 : 17) + (on ? 5 : 0)) * z, lw: (on || big ? 2.2 : 1.7) * z };
}
/** the white bead: the time under his thumb, else the time now; null on another day */
const bead = (w, hh) => { const m = S.scrub ? S.scrub.m : S.T && S.day === S.T.day ? S.T.min : -1; if (m < 0) return null; const [x, y] = edge(m, w, hh), z = zOf(w); return { x, y: y + 9 * z, r: 10 * z, z }; };
function draw(c, w, hh, dt) {
  const T = S.T; if (!T) return;
  /* the sun follows its goal: with the thumb at once, home again in about a second */
  const d = S.goal - S.sun, k = S.scrub != null ? 1 - Math.exp(-dt * 26) : 1 - Math.exp(-dt * 4.2);
  if (Math.abs(d) > 0.5) { S.sun = calm() ? S.goal : S.sun + d * (k || 0); wind(); if (S.vid === null || !S.ready) still(S.sun); }
  const z = zOf(w), isT = S.day === T.day, P = S.scrub || S.pick;
  /* the hour he is choosing: a beam standing on the horizon */
  if (P && !P.past) {
    const [x0, y0] = edge(P.s, w, hh), [x1, y1] = edge(P.e, w, hh), top = 96 * z, g = c.createLinearGradient(0, y0 - top, 0, y0);
    g.addColorStop(0, 'rgba(214,228,255,0)'); g.addColorStop(1, P.x ? 'rgba(214,228,255,.34)' : 'rgba(236,243,255,.8)');
    c.fillStyle = g; c.beginPath(); c.moveTo(x0, y0); c.lineTo(x0, y0 - top); c.lineTo(x1, y1 - top); c.lineTo(x1, y1); c.closePath(); c.fill();
  }
  /* his blocks: light on the ground along the edge */
  const arc = (a, b, off, hex, al, wd) => { c.beginPath(); for (let i = 0; i <= 8; i++) { const [x, y] = edge(a + (b - a) * i / 8, w, hh); if (i) c.lineTo(x, y + off); else c.moveTo(x, y + off); } c.strokeStyle = hex; c.globalAlpha = al; c.lineWidth = wd; c.stroke(); c.globalAlpha = 1; };
  c.lineCap = 'round';
  for (const y of S.rows) {
    const over = y.x.done || isPast(S.day, y.e, T), hex = catHex(y.x), a = y.s + 5, b = Math.max(y.s + 9, y.e - 5), al = y.x.bg ? .5 : over ? .42 : 1;
    if (!over && !y.x.bg) arc(a, b, 9 * z, hex, .22, 13 * z);
    arc(a, b, 9 * z, hex, al, (y.x.bg ? 3 : 5) * z);
  }
  /* the hours */
  for (let i = 0; i < 24; i++) {
    const k = mark(i, w, hh), { m, x, y } = k, past = isPast(S.day, m, T);
    const near = P ? Math.max(0, 1 - Math.abs(m - (P.s + P.e) / 2) / 110) : 0, len = k.len + near * 12 * z;
    const g = c.createLinearGradient(0, y - len, 0, y), al = past && !near ? .55 : 1;
    g.addColorStop(0, `rgba(255,255,255,${al})`); g.addColorStop(1, `rgba(255,255,255,${al * .85})`);
    for (const [lw, a] of [[9, .07], [6, .09], [4, .12]]) { c.strokeStyle = `rgba(24,48,128,${a})`; c.lineWidth = lw * z; c.beginPath(); c.moveTo(x, y - len); c.lineTo(x, y - 4 * z); c.stroke(); }
    c.strokeStyle = g; c.lineWidth = k.lw; c.beginPath(); c.moveTo(x, y - len); c.lineTo(x, y - 1); c.stroke();
  }
  /* the bots' news and the account deadlines: a small ring over their hour (not his blocks; the reading names them) */
  for (const k of S.marks) { const [x, y] = edge(k.m, w, hh); c.globalAlpha = isPast(S.day, k.m, T) ? .45 : 1; c.strokeStyle = '#fff'; c.lineWidth = 1.8 * z; c.beginPath(); c.arc(x, y - 42 * z, 3.6 * z, 0, 7); c.stroke(); c.globalAlpha = 1; }
  /* the names of four hours, and the time now (or the time under his thumb) */
  const base = edge(0, w, hh)[1] + 34 * z, lead = S.scrub ? S.scrub.m : isT ? T.min : -999, [lx, ly] = edge(lead, w, hh), say = lead < 0 ? '' : S.scrub ? short(S.scrub.x ? Math.floor(lead / SNAP) * SNAP : S.scrub.s) : at(lead);
  c.textAlign = 'center'; c.textBaseline = 'alphabetic'; const fs = Math.max(13, 13 * Math.min(1.25, z)); let half = 0, cx = lx;
  if (say) {
    c.font = `600 ${fs}px -apple-system, "SF Pro Text", Inter, system-ui, sans-serif`; half = c.measureText(say).width / 2; cx = Math.max(half + 20, Math.min(w - half - 20, lx));
    c.fillStyle = '#fff'; c.beginPath(); c.arc(lx, ly + 9 * z, 4.4 * z, 0, 7); c.fill(); c.globalAlpha = .28; c.beginPath(); c.arc(lx, ly + 9 * z, 10 * z, 0, 7); c.fill(); c.globalAlpha = 1;
    c.fillText(say, cx, base);
  }
  c.font = `500 ${fs}px -apple-system, "SF Pro Text", Inter, system-ui, sans-serif`; c.fillStyle = '#C3CEE2';
  for (const m of [0, 360, 720, 1080]) {
    const s = m === 720 ? 'Noon' : short(m), q = c.measureText(s).width / 2, [x] = edge(m, w, hh), X = Math.max(q + 20, x); if (say && Math.abs(X - cx) < q + half + 8) continue; c.fillText(s, X, base);
  }
}

/* ------------------------------------------------------------------ the words over it */
function words() {
  const box = $('dwSay'), rd = $('dwRead'), P = S.scrub; if (!box || !rd) return;
  box.classList.toggle('off', !!P); rd.hidden = !P; if (!P) { S.say = ''; return; }
  const k = P.x ? P.x.title : P.past ? at(P.s) : times(P.s, P.e), near = S.marks.find((y) => y.m >= P.s && y.m < P.s + 60), also = near ? `${near.x.title} at ${at(near.m)}` : '';
  const sub = (P.x ? times(P.s, P.e) : P.past ? 'Already behind you' : `Free until ${till(P.to)}`) + (also ? `. ${also}` : P.x || P.past ? '' : '. Let go to plan it');
  if (S.say === k + sub) return; S.say = k + sub;
  clear(rd); rd.append(h('p', { class: 'hs-line', text: k }), h('p', { class: 'hs-sub', text: sub }));
}
function slider() {
  const el = $('dwDrag'), P = S.scrub || S.pick, m = P ? P.s : S.day === S.T.day ? S.T.min : 720;
  el.setAttribute('aria-valuenow', String(Math.round(m)));
  el.setAttribute('aria-valuetext', P ? (P.x ? `${at(P.s)}, ${P.x.title}` : P.past ? `${at(P.s)}, past` : `${times(P.s, P.e)}, free`) : at(m));
}
function wire() {
  const el = $('dwDrag'); let id = null, x0 = 0, moved = false, was = null;
  const where = (e) => { const r = el.getBoundingClientRect(), m = Math.max(0, Math.min(1439, minuteAt(e.clientX - r.left, r.width))); const p = pickAt(S.day, m, S.T); p.m = m; return p; };
  const show = (p) => { S.scrub = p; S.goal = p.m; A.drag = A.drag || { on: true, dawn: true }; words(); slider(); S.view.redraw(); };
  const stop = () => { const late = A.drag && A.drag.dawn && A.drag.late; if (A.drag && A.drag.dawn) A.drag = null; id = null; S.scrub = null; S.goal = home(); root.classList.remove('dw-on'); words(); S.view.redraw(); return late; };
  el.addEventListener('pointerdown', (e) => {
    if (id != null || !e.isPrimary || (e.pointerType === 'mouse' && e.button !== 0) || (e.pointerType !== 'mouse' && e.clientX < 14)) return;   // the back swipe starts at the edge
    id = e.pointerId; x0 = e.clientX; moved = false; was = S.pick; try { el.setPointerCapture(id); } catch (x) { /* ok */ }
  });
  el.addEventListener('pointermove', (e) => { if (e.pointerId !== id) return; if (!moved && Math.abs(e.clientX - x0) < 4) return; if (!moved) { moved = true; S.pick = null; root.classList.add('dw-on'); } show(where(e)); });
  el.addEventListener('pointerup', (e) => { if (e.pointerId !== id) return; const p = where(e); stop(); S.pick = p.past ? null : p; if (p.past) toast(`${at(p.s)} is behind you`); A.render(); });
  const drop = (e) => { if (e.pointerId !== id) return; const late = stop(); S.pick = was; if (late || moved) A.render(); };
  el.addEventListener('pointercancel', drop); el.addEventListener('lostpointercapture', drop);
  el.addEventListener('keydown', (e) => {
    const d = { ArrowRight: SNAP, ArrowUp: SNAP, ArrowLeft: -SNAP, ArrowDown: -SNAP, PageUp: 180, PageDown: -180 }[e.key];
    if (e.key === 'Enter' && S.pick) { e.preventDefault(); const i = $('dwNew') || document.querySelector('#wcSlot button'); if (i) i.focus(); return; }
    if (e.key === 'Escape' && S.pick) { S.pick = null; A.render(); return; }
    if (!d) return; e.preventDefault();
    const from = S.pick ? (d > 0 && S.pick.x ? S.pick.e - SNAP : S.pick.s) : Math.floor((S.day === S.T.day ? S.T.min : 720) / SNAP) * SNAP;
    const p = pickAt(S.day, from + d, S.T); if (p.past) return; S.pick = p; A.render();
  });
}
const home = () => (S.pick ? S.pick.s : S.day === S.T.day ? S.T.min : 720);

/** each draw of Today: say = the words (wchero.js), bar = the day before / after */
export function dawn(day, T, list, say, bar) {
  const box = $('dwSay'); if (!box) return;
  if (S.day && S.day !== day && S.pick && S.pick.day !== day) S.pick = null;
  S.T = T; S.rows = rowsOf(list); S.marks = list.filter((x) => x.kind === 'econ' || x.kind === 'k7').map((x) => ({ x, m: C.toMin(x.start) }));
  if (S.pick) { const p = pickAt(day, S.pick.s, T); S.pick = p.past || (S.pick.x && !p.x) ? null : p; }   // what he picked is filled or gone by now
  S.day = day; S.goal = home();
  clear(box); box.appendChild(say); const d = $('dwDays'); clear(d); d.appendChild(bar);
  if (!S.view) {
    /* the film ends at noon on this horizon: after it (once per app open) the sun travels from there to now; without a film it is there at once */
    S.sun = S.goal; let sweep = false; if (window.HS && !calm() && root.classList.contains('oly-intro-on')) window.HS.once('dawn', () => { sweep = true; });
    if (sweep) S.sun = 720;
    const v = $('dwView'); S.still = v.querySelector('img') || v.appendChild(h('img', { alt: '', decoding: 'async' })); still(S.sun);
    S.view = stage(v); wire(); film(); lively();
    /* the window crossed 700 px (an iPad turned, a window pulled wider): the other picture, the other layout */
    if (BIG.addEventListener) BIG.addEventListener('change', () => { if (S.vid) S.vid.remove(); S.vid = null; S.ready = false; S.still.dataset.n = ''; still(S.sun); film(); A.render(); });
  } else if (!S.ready) still(S.goal);
  slider(); if (S.life) S.life.words(); S.view.redraw();
}
export const dawnState = S;
