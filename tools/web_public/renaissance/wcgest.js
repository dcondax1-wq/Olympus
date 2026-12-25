/* THUMB GESTURES for every Planner page (t-planner 2026-12-25), one controller on the page's #view:
 *   swipe right   any row with a tick box: done (it presses the row's own box, so every rule of that row still applies)
 *   swipe left    an open task: tomorrow
 *   hold + drag   a block of the day ribbon: another time (wcribbon.js); a task row anywhere else: another day (seven days appear above the tab bar)
 * A vertical move is always the page scrolling. Nothing here is the only way: the box, the grip's choices and the task's own sheet do the same. */
import * as C from './plancore.js?v=6';
import { A, h, now, commit, snap, icon } from './planui.js?v=8';
import { dragStart } from './wcribbon.js?v=2';

const HOLD = 260, SLOP = 9, GO = 84;
let G = null, eat = 0;
const taskOf = (el) => (el && el.dataset.id ? A.tasks.find((t) => t.id === el.dataset.id) : null);
const live = (el) => { const t = taskOf(el); return t && !t.done ? t : null; };

function toDay(id, day, word) {
  const u = snap(), T = now(); if (!C.moveTasks(A.tasks, [id], day, T.ms)) return;
  for (const t of A.tasks) if (t.id === id && t.top && t.top !== day) t.top = '';
  commit(`Moved to ${word || C.dayWordLc(day, T.day)}`, u);
}
const nextDay = () => { const T = now(), on = A.route === 'daily' && A.day > T.day ? A.day : T.day; return C.addDays(on, 1); };

/* ------------------------------------------------------------------ swipe */
function swipeStart(g) {
  const el = g.el, box = el.querySelector('.wc-check'), face = el.querySelector('.rb-card');
  g.box = box && box.getAttribute('aria-pressed') !== 'true' && !box.disabled ? box : null; g.task = live(el);
  g.right = !!g.box || (el.classList.contains('rb-it') && !!g.task); g.left = !!g.task;
  g.face = face || el; g.mode = 'swipe'; el.classList.add('swiping');
  if (!face) { g.under = h('span', { class: 'wc-under', 'aria-hidden': 'true' }); el.prepend(g.under); } else g.under = el.querySelector('.rb-under');
}
function swipeMove(g, dx) {
  const ok = dx > 0 ? g.right : g.left, x = ok ? Math.sign(dx) * Math.min(150, Math.abs(dx)) : dx * 0.12, ready = ok && Math.abs(dx) > GO;
  g.x2 = x; g.ready = ready;
  if (g.face === g.el) { g.el.style.setProperty('--sx', x.toFixed(1) + 'px'); g.el.classList.add('sx'); } else g.face.style.transform = `translate3d(${x.toFixed(1)}px, 0, 0)`;
  const side = dx > 0 ? 'right' : 'left';
  if (g.side !== side) { g.side = side; g.under.textContent = ''; if (ok) g.under.append(icon(side === 'right' ? 'check' : 'chev-r'), h('span', { text: side === 'right' ? 'Done' : nextDay() === C.addDays(now().day, 1) ? 'Tomorrow' : 'Next day' })); g.under.dataset.side = ok ? side : ''; }
  g.under.classList.toggle('ready', ready);
}
function swipeEnd(g, go) {
  const { el, face, under } = g, was = g.x2 || 0, side = g.side, act = go && g.ready, id = g.task && g.task.id;
  if (act && side === 'left') { clean(g); toDay(id, nextDay()); return; }
  clean(g);
  if (Math.abs(was) > 1 && face.animate && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    if (face === el) [...el.children].forEach((k) => k.animate([{ transform: `translateX(${was}px)` }, { transform: 'none' }], { duration: 200, easing: 'cubic-bezier(.2,.8,.2,1)' }));
    else face.animate([{ transform: `translateX(${was}px)` }, { transform: 'none' }], { duration: 200, easing: 'cubic-bezier(.2,.8,.2,1)' });
  }
  if (act && side === 'right') { if (g.box) g.box.click(); else if (id) { const m = el.querySelector('.main'); const u = snap(), T = now(); C.complete(A.tasks, id, T.ms, T.day); commit('Done', u); if (m) m.blur(); } }
}
function clean(g) {
  g.el.classList.remove('swiping', 'sx'); g.el.style.removeProperty('--sx');
  if (g.face !== g.el) { g.face.style.transform = ''; g.under.textContent = ''; g.under.dataset.side = ''; g.under.classList.remove('ready'); } else g.under.remove();
}

/* ------------------------------------------------------------------ hold a task row: drop it on a day */
function dockStart(el, e) {
  const t = live(el); if (!t) return null;
  const T = now(), days = [0, 1, 2, 3, 4, 5, 6].map((k) => C.addDays(T.day, k));
  const dock = h('div', { class: 'wc-dock', 'aria-hidden': 'true' }, h('p', { text: 'Drop it on a day' }), h('div', {}, days.map((d, i) => h('span', { 'data-day': d, class: d === t.due ? 'is' : '' }, h('small', { text: i === 0 ? 'Today' : C.WD[C.dow(d)] }), h('b', { text: String(Number(d.slice(8))) })))));
  const ghost = h('div', { class: 'wc-ghost', 'aria-hidden': 'true', text: t.text });
  document.body.append(dock, ghost); el.classList.add('held'); document.documentElement.classList.add('wc-dragging');
  A.drag = { on: true }; let hit = null;
  const move = (ev) => {
    ghost.style.transform = `translate3d(${(ev.clientX - ghost.offsetWidth / 2).toFixed(1)}px, ${(ev.clientY - 66).toFixed(1)}px, 0)`;
    const r = dock.getBoundingClientRect(), cells = [...dock.querySelectorAll('[data-day]')];
    const n = ev.clientY >= r.top - 12 ? cells.find((c) => { const q = c.getBoundingClientRect(); return ev.clientX >= q.left - 3 && ev.clientX <= q.right + 3; }) : null;
    if (n !== hit) { if (hit) hit.classList.remove('hit'); hit = n; if (hit) hit.classList.add('hit'); }
  };
  const done = (go) => {
    const late = A.drag && A.drag.late; A.drag = null; dock.remove(); ghost.remove(); el.classList.remove('held'); document.documentElement.classList.remove('wc-dragging');
    if (go && hit && hit.dataset.day !== t.due) toDay(t.id, hit.dataset.day); else if (late) A.render();
  };
  move(e);
  return { move, end: () => done(true), cancel: () => done(false) };
}

/* ------------------------------------------------------------------ the controller */
function lift(e) {
  const rib = G.el.classList.contains('rb-it');
  const d = rib ? (G.el.classList.contains('mv') ? dragStart(G.el, e) : null) : dockStart(G.el, e);
  if (d) { G.mode = 'drag'; G.d = d; try { getSelection().removeAllRanges(); } catch (x) { /* ok */ } }
}
function finish(go) {
  const g = G; G = null; if (!g) return; clearTimeout(g.t);
  if (g.mode) eat = Date.now() + 400;
  if (g.mode === 'swipe') swipeEnd(g, go); else if (g.mode === 'drag') { if (go) g.d.end(); else g.d.cancel(); }
}
export function gestures(view) {
  view.addEventListener('pointerdown', (e) => {
    if (G) { finish(false); return; }
    if (!e.isPrimary || (e.pointerType === 'mouse' && e.button !== 0) || e.target.closest('input, select, textarea, summary')) return;
    const el = e.target.closest('.rb-it, .wc-row'); if (!el || !view.contains(el)) return;
    const grip = !!e.target.closest('.rb-grip');
    G = { el, id: e.pointerId, x: e.clientX, y: e.clientY, grip, last: e, mode: '', mouse: e.pointerType === 'mouse', t: 0 };
    if (!grip && !e.target.closest('.wc-check')) G.t = setTimeout(() => { if (G && !G.mode) lift(G.last); }, HOLD);
  });
  addEventListener('pointermove', (e) => {
    const g = G; if (!g || e.pointerId !== g.id) return;
    g.last = e; const dx = e.clientX - g.x, dy = e.clientY - g.y;
    if (!g.mode) {
      if (g.grip || (g.mouse && g.el.classList.contains('mv'))) { if (Math.abs(dy) > 4 && Math.abs(dy) >= Math.abs(dx)) { clearTimeout(g.t); lift(e); } else if (g.grip) return; }
      if (!G.mode && Math.abs(dy) > SLOP && Math.abs(dy) >= Math.abs(dx)) { finish(false); return; }
      if (!G.mode && Math.abs(dx) > SLOP && Math.abs(dx) > Math.abs(dy) * 1.3) {
        if (g.x < 18) { finish(false); return; }   // the phone's own back swipe starts at the edge
        clearTimeout(g.t); swipeStart(g);
      }
    }
    if (g.mode === 'swipe') swipeMove(g, dx); else if (g.mode === 'drag') g.d.move(e);
  });
  addEventListener('pointerup', (e) => { if (G && e.pointerId === G.id) finish(true); });
  addEventListener('pointercancel', (e) => { if (G && e.pointerId === G.id) finish(false); });
  addEventListener('blur', () => { if (G) finish(false); });
  addEventListener('keydown', (e) => { if (G && e.key === 'Escape') finish(false); });
  view.addEventListener('contextmenu', (e) => { if (G && (G.mode || e.target.closest('.rb-it.mv, .wc-row[data-id]'))) e.preventDefault(); });
  /* the tap that ends a gesture is not a tap on the row */
  view.addEventListener('click', (e) => { if (e.isTrusted && e.detail && Date.now() < eat) { e.preventDefault(); e.stopPropagation(); eat = 0; } }, true);
}
/** after each draw: a held or swiped row keeps the page still (needs a non-passive listener on the row itself, there before the touch) */
export function arm(view) {
  const f = (e) => { if (G && G.mode && e.cancelable) e.preventDefault(); };
  view.querySelectorAll('.rb-it, .wc-row').forEach((r) => r.addEventListener('touchmove', f, { passive: false }));
}
