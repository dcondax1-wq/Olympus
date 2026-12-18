/* THE DAY ARC: Today's hero (day-1218-planner; owner 12-18: "think millionaire ... 3D, quality effects, improve the planner").
 * Next up sits under a shallow glass arc that is the day itself: his day start on the left, his day end on the right (Settings > Your day,
 * stretched to fit what is on the day), the day's events, timed tasks and planned blocks glowing on it in their calendar colours, the part of
 * the day already behind him drawn in the accent, and a bead at now. 2.5D: the arc floats over its own soft shadow; a touch tilts it (light
 * parallax, a spring back on release), a slow drift keeps it alive on the full perf tier (OlyPerf), and a glass sheen follows the tilt.
 * The arc is decoration (aria-hidden): every time and name it shows is also in the text under it and in Time blocks. It never shows an
 * account, a balance or a money number. Motion: transform / opacity only, plus one 0.9 s draw of the day-so-far line the first time Today
 * shows in a visit; none with Reduce Motion or OlyPerf 'off'; paused while a dashboard intro plays (html.oly-intro-on). No storage here. */
import * as C from './plancore.js?v=5';
import { A, h, icon, whereOf } from './planui.js?v=6';

const NS = 'http://www.w3.org/2000/svg';
/* the arc: a circle of radius R around (CX, CY); it runs from angle -TH (the day start, bottom left) over the top to +TH (the day end, bottom
   right) inside a 340 x 124 box, so its ends sit at (14, 112) and its top at (170, 14) */
const VW = 340, VH = 124, CX = 170, R = 173.2, CY = 187.2, TH = 1.1223;
const pt = (t) => [CX + R * Math.sin(t), CY - R * Math.cos(t)];
const f2 = (v) => v.toFixed(2);
const ptr = (t, r) => [CX + r * Math.sin(t), CY - r * Math.cos(t)];
const arcD = (t1, t2, r = R) => { const [x1, y1] = ptr(t1, r), [x2, y2] = ptr(t2, r); return `M${f2(x1)} ${f2(y1)}A${r} ${r} 0 0 1 ${f2(x2)} ${f2(y2)}`; };
function s(tag, at, ...kids) {
  const e = document.createElementNS(NS, tag);
  for (const k of Object.keys(at || {})) if (at[k] != null) e.setAttribute(k, String(at[k]));
  for (const c of kids) if (c) e.appendChild(c);
  return e;
}
const endOf = (x) => { const a = C.toMin(x.start), e = x.end ? C.toMin(x.end) : a + 30; return e > a ? e : a + 30; };
const lab = (m) => (m <= 0 || m >= 1440 ? 'Midnight' : m === 720 ? 'Noon' : C.fmtTime(C.toHm(m)).replace(':00 ', ' '));
const catVar = (x) => (x.kind === 'fixed' ? 'var(--c-fixed)' : x.kind === 'task' || x.kind === 'block' ? 'var(--wc-blue)' : `var(--c-${x.cal || 'work'}, var(--wc-blue))`);

/** the day's span on the arc: his day (wake .. sleep), stretched to every item and to now, whole hours */
function spanOf(day, T, rows) {
  const W = typeof C.dayWindow === 'function' ? C.dayWindow((A.st && A.st.prefs) || {}) : { wake: 420, sleep: 1320 };
  let a = W.wake, z = W.sleep;
  if (!(z > a)) { a = 420; z = 1320; }
  for (const x of rows) { const v = C.toMin(x.start); if (v == null) continue; a = Math.min(a, v); z = Math.max(z, endOf(x)); }
  if (day === T.day) { a = Math.min(a, T.min); z = Math.max(z, T.min + 1); }
  a = Math.max(0, Math.floor(a / 60) * 60); z = Math.min(1440, Math.ceil(z / 60) * 60);
  if (z - a < 240) z = Math.min(1440, a + 240);
  return [a, z];
}

/** the arc itself (decorative): track, hour ticks, the day's items, the day so far, the bead at now. Returns [the stage, its two end labels]. */
export function dayArc(day, T, rows) {
  const [a, z] = spanOf(day, T, rows), isT = day === T.day;
  const ang = (m) => -TH + 2 * TH * Math.max(0, Math.min(1, (m - a) / (z - a)));
  const full = arcD(-TH, TH);
  const ticks = s('g', { class: 'tk' });
  for (let m = a + 60; m < z; m += 60) {
    const t = ang(m), big = m % 360 === 0, r1 = R - 11, r2 = R - (big ? 18 : 14);
    ticks.appendChild(s('line', { x1: f2(CX + r1 * Math.sin(t)), y1: f2(CY - r1 * Math.cos(t)), x2: f2(CX + r2 * Math.sin(t)), y2: f2(CY - r2 * Math.cos(t)), class: big ? 'big' : null }));
  }
  const blocks = s('g', { class: 'bk' }), glow = s('g', { class: 'gl' }), marks = s('g', { class: 'mk' });
  const cap = 4.2 / R;   // the round caps stay inside the item's own time
  for (const x of rows) {
    const s0 = C.toMin(x.start), e0 = endOf(x);
    if (s0 == null || e0 <= a || s0 >= z) continue;
    if (x.kind === 'econ') { const [px, py] = pt(ang(s0)), k = (R + 11) / R; marks.appendChild(s('circle', { cx: f2(CX + (px - CX) * k), cy: f2(CY + (py - CY) * k), r: 2.4 })); continue; }
    const t1 = ang(s0), t2 = ang(e0), m = Math.max(0, Math.min(cap, (t2 - t1) / 2 - 0.0005));
    const cur = isT && s0 <= T.min && e0 > T.min, past = day < T.day || (isT && e0 <= T.min);
    const d = arcD(t1 + m, t2 - m), p = s('path', { d, class: 'b' + (cur ? ' cur' : '') + (past ? ' past' : '') + (x.bg ? ' bg' : '') });
    p.style.setProperty('--cat', catVar(x));
    blocks.appendChild(p);
    if (!past && !x.bg) { const g = s('g', {}, s('path', { d, class: 'g2' }), s('path', { d, class: 'g1' })); g.style.setProperty('--cat', catVar(x)); glow.appendChild(g); }   // today's blocks glow (a soft two-step halo, no blur filter)
  }
  const svg = s('svg', { class: 'wc-arc', viewBox: `0 0 ${VW} ${VH}`, 'aria-hidden': 'true', focusable: 'false' });
  /* layers, back to front: the floating shadow, the glass groove (track + its top light), the hour ticks, the items, the day so far */
  const back = s('g', { class: 'fl' }, glow, s('path', { d: full, class: 'trk' }), s('path', { d: arcD(-TH, TH, R + 2.4), class: 'lit' }), ticks, marks, blocks);
  const nowM = isT ? Math.max(a, Math.min(z, T.min)) : null;
  if (nowM != null && nowM > a) back.appendChild(s('path', { d: arcD(-TH, ang(nowM)), class: 'sofar', pathLength: '1' }));
  svg.appendChild(back);
  const shade = s('svg', { class: 'wc-arc-sh', viewBox: `0 0 ${VW} ${VH}`, 'aria-hidden': 'true', focusable: 'false' }, s('path', { d: full }));
  const stage = h('span', { class: 'wc-hero-stage', 'aria-hidden': 'true' }, shade, h('span', { class: 'wc-hero-float' }, svg));
  if (nowM != null) {
    const [bx, by] = pt(ang(nowM));
    const bead = h('span', { class: 'wc-bead' }); bead.style.left = (bx / VW * 100).toFixed(2) + '%'; bead.style.top = (by / VH * 100).toFixed(2) + '%';
    stage.lastChild.appendChild(bead);
  }
  return [stage, h('span', { class: 'wc-arc-l', 'aria-hidden': 'true', text: lab(a) }), h('span', { class: 'wc-arc-r', 'aria-hidden': 'true', text: lab(z) })];
}

/* ------------------------------------------------------------------ the hero: Next up under the arc */
/** x = the item on now or next (null = nothing left); cur = it is on now; nd = its day; nx = what comes after the current one */
export function heroCard(day, T, rows, x, cur, nd, nx, onopen) {
  const isT = day === T.day, [stage, la, lz] = dayArc(day, T, rows);
  /* the dome holds the readout (how soon, big); the name and the details sit under the arc, flat and crisp */
  const top = (kw, big) => h('span', { class: 'wc-hero-top' }, stage, la, lz, h('span', { class: 'wc-hero-dial' }, h('span', { class: 'k', text: kw }), h('span', { class: 'big', text: big })),
    h('span', { class: 'wc-hero-sheen', 'aria-hidden': 'true' }));
  let el;
  if (!x) {
    el = h('div', { class: 'wc-next wc-hero none', id: 'wcNext', role: 'status' }, top(isT ? 'Next up' : 'First up', isT ? 'Clear' : 'Open day'),
      h('span', { class: 'wc-hero-tx' }, h('b', { text: isT ? 'The rest of today is yours' : 'Nothing scheduled yet' }),
        h('span', { class: 'wc-meta', text: 'Add an event or a timed task and it shows on this arc.' })));
  } else {
    const w = whereOf(x), tmw = nd !== T.day, mins = (tmw ? 1440 : 0) + C.toMin(x.start) - T.min;
    const when = cur ? `Until ${C.fmtTime(C.toHm(endOf(cur)))}` : isT ? `${tmw ? 'Tomorrow ' : ''}${C.fmtTime(x.start)}, in ${C.fmtDur(mins)}` : C.fmtTime(x.start) + (x.end && x.kind !== 'econ' ? ' – ' + C.fmtTime(x.end) : '');
    const kw = cur ? 'Now' : isT ? (tmw ? 'Next up · Tomorrow' : 'Next up') : 'First up';
    const big = cur ? `until ${C.fmtTime(C.toHm(endOf(cur)))}` : isT ? `in ${C.fmtDur(mins)}` : C.fmtTime(x.start);
    const range = C.fmtTime(x.start) + (x.end && x.kind !== 'econ' ? ' – ' + C.fmtTime(x.end) : '');
    const then = cur && nx ? `Then ${tmw ? 'tomorrow ' : ''}${C.fmtTime(nx.start)}: ${nx.title}` : '';
    el = h('button', { type: 'button', class: 'wc-next wc-hero' + (cur ? ' is-now' : ''), id: 'wcNext', onclick: onopen, 'aria-label': `${cur ? 'Now' : isT ? 'Next up' : 'First up'}: ${x.title}, ${when}` },
      top(kw, big),
      h('span', { class: 'wc-hero-tx' }, h('b', { text: x.title }),
        h('span', { class: 'wc-meta' }, h('span', { class: 'nw', text: range }), w.text ? h('span', { class: 'wh' }, icon(w.icon || 'pin'), w.text) : null),
        then ? h('span', { class: 'wc-meta then', text: then }) : null));
  }
  live(el);
  return el;
}

/* ------------------------------------------------------------------ motion: the draw-in, the touch tilt (a spring), held during an intro */
const root = document.documentElement;
const introOn = () => root.classList.contains('oly-intro-on');
function still() {
  const P = window.OlyPerf;
  if (P && P.tier === 'off') return true;
  try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; }
}
/* the draw-in plays once a visit, the first time the arc is on screen with no intro over it; a redraw in the middle of it (live data, a
   tick) carries on from where it was (a negative delay), so the line never starts over */
const DRAW = { at: 0 };
try {
  new MutationObserver(() => { if (!DRAW.at && !introOn() && document.querySelector('.wc-hero')) DRAW.at = performance.now(); }).observe(root, { attributes: true, attributeFilter: ['class'] });
} catch (e) { /* no observer: the draw starts with the next render */ }
function drawIn(el) {
  if (still()) return;
  if (introOn()) { el.classList.add('draw'); return; }   // paused by the CSS until the intro is gone
  if (!DRAW.at) DRAW.at = performance.now();
  const t = performance.now() - DRAW.at;
  if (t > 1500) return;
  el.classList.add('draw'); el.style.setProperty('--draw-t', `${-Math.round(t)}ms`);
}
const S = { x: 0, y: 0, vx: 0, vy: 0, tx: 0, ty: 0, on: false, stop: null, el: null, unvis: null };
function paint() {
  const el = S.el; if (!el) return;
  const f = el.querySelector('.wc-hero-float'), sh = el.querySelector('.wc-arc-sh'), stg = el.querySelector('.wc-hero-stage'), gl = el.querySelector('.wc-hero-sheen');
  if (stg) stg.style.transform = `rotateX(${f2(S.y * -8)}deg) rotateY(${f2(S.x * 10)}deg)`;
  if (f) f.style.translate = `${f2(S.x * 5)}px ${f2(S.y * 3)}px`;
  if (sh) sh.style.translate = `${f2(S.x * -6)}px ${f2(S.y * -3)}px`;
  if (gl) gl.style.transform = `translateX(${f2(-12 + S.x * 30)}%)`;
}
function step(t, dt) {
  if (!S.el || !S.el.isConnected) { S.stop = null; return false; }
  const k = Math.min(0.05, (dt || 16.7) / 1000);
  S.vx += (170 * (S.tx - S.x) - 19 * S.vx) * k; S.x += S.vx * k;
  S.vy += (170 * (S.ty - S.y) - 19 * S.vy) * k; S.y += S.vy * k;
  if (!S.on && Math.abs(S.tx - S.x) + Math.abs(S.ty - S.y) < 0.002 && Math.abs(S.vx) + Math.abs(S.vy) < 0.01) { S.x = S.tx; S.y = S.ty; S.vx = S.vy = 0; paint(); S.stop = null; return false; }
  paint();
  return true;
}
function run() {
  if (S.stop || !S.el) return;
  const P = window.OlyPerf;
  if (P && typeof P.raf === 'function') { S.stop = P.raf(step, { el: S.el }); return; }
  let go = true, last = 0;
  const f = (t) => { if (!go) return; const dt = last ? t - last : 16.7; last = t; if (step(t, dt) === false) { go = false; return; } requestAnimationFrame(f); };
  S.stop = () => { go = false; }; requestAnimationFrame(f);
}
function aim(x, y) {
  if (!S.el || still() || introOn()) return;
  const r = S.el.getBoundingClientRect(); if (!r.width || !r.height) return;
  S.tx = Math.max(-1, Math.min(1, ((x - r.left) / r.width) * 2 - 1)); S.ty = Math.max(-1, Math.min(1, ((y - r.top) / r.height) * 2 - 1)); S.on = true; run();
}
function rest() { S.on = false; S.tx = 0; S.ty = 0; if (S.el) run(); }
/** a new hero (Today redraws often): it takes over the tilt where the old one was, so a redraw never jumps */
function live(el) {
  if (S.stop) { S.stop(); S.stop = null; }
  if (S.unvis) { S.unvis(); S.unvis = null; }
  S.el = el; drawIn(el);
  /* off screen (scrolled down to the tasks): the drift and the bead's breath rest */
  const P = window.OlyPerf;
  if (P && typeof P.visible === 'function') S.unvis = P.visible(el, (v) => el.classList.toggle('wc-hero-away', !v), '0px');
  if (S.x || S.y) { paint(); run(); }
  const touch = (e) => { const p = e.touches && e.touches[0]; if (p) aim(p.clientX, p.clientY); };
  el.addEventListener('touchstart', touch, { passive: true });
  el.addEventListener('touchmove', touch, { passive: true });
  el.addEventListener('touchend', rest, { passive: true });
  el.addEventListener('touchcancel', rest, { passive: true });
  el.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse') aim(e.clientX, e.clientY); });
  el.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') rest(); });
}
