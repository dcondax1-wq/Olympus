// AN ANSWER THAT COMES IN WORD BY WORD (the page's and the Claude app's): createRich(host, { motion, onGrow, onEnd }) -> { words(md), done(md, { sources }) -> Promise, clear(), busy, get md }
//   words(md)   ALL the words so far, as often as they come; a big piece is let out evenly, a slow trickle at once, and it never runs more than about half a second behind
//   done(md)    these are the final words: what is left comes in under a second, then half-open marks are closed for good
// The page is measured by nobody here; onGrow says that it grew. Only text and our own elements, nothing is fetched except a picture from an allowed place (parse.js okPic).
import { parse } from './parse.js?v=1';
import { createPaint } from './paint.js?v=1';
export { parse, shaped, plainOf, copyOf, nextOf, okLink, okPic } from './parse.js?v=1';
export function createRich(host, o = {}) {
  const P = createPaint(host, o), moves = () => !(o.motion && !o.motion()); let goal = '', far = [], shown = 0, raf = 0, last = 0, drawn = 0, src = [], end = null, x = 0;
  const show = (open, fast) => { const t = open ? goal.slice(0, shown) : goal; P.draw(parse(t, { open }), { sources: src, far, fast }); if (o.onGrow) o.onGrow(); };
  const stop = () => { cancelAnimationFrame(raf); raf = 0; };
  function close() { stop(); shown = goal.length; show(false); host.removeAttribute('data-run'); const e = end; end = null; if (e) e.ok(); if (o.onEnd) o.onEnd(); }
  function tick(t) {
    raf = 0; const dt = Math.min(.1, last ? (t - last) / 1000 : .016); last = t; const back = goal.length - shown; if (back <= 0) { if (end) close(); else last = 0; return; }
    x += dt * (end ? Math.max(260, Math.min(6000, back * 5)) : Math.max(55, Math.min(1400, back * 2.4))); if (x >= 1) { const n = Math.min(goal.length, shown + Math.floor(x)); let k = n; if (n < goal.length) { k = Math.max(goal.lastIndexOf(' ', n), goal.lastIndexOf('\n', n)) + 1; if (k <= shown) k = n - shown > 24 ? n : shown; } if (k > shown && (t - drawn > 30 || k === goal.length)) { x = Math.max(0, x - (k - shown)); shown = k; drawn = t; show(true); } }
    raf = requestAnimationFrame(tick);
  }
  const run = () => { if (!raf) raf = requestAnimationFrame(tick); };
  const take = (md) => { const s = String(md == null ? '' : md); if (!s.startsWith(goal.slice(0, shown))) { let k = 0; const n = Math.min(shown, s.length); while (k < n && s[k] === goal[k]) k++; shown = k; } if (s !== goal) { goal = s; far = parse(s, { open: true }); } };
  return {
    words(md) { if (end) return; take(md); host.setAttribute('data-run', '1'); if (!moves() || document.hidden) { shown = goal.length; show(true, true); return; } run(); },
    done(md, e = {}) { take(md == null ? goal : md); far = parse(goal); if (e.sources) src = e.sources; if (!moves() || document.hidden || e.now) { shown = goal.length; show(false, true); host.removeAttribute('data-run'); if (o.onEnd) o.onEnd(); return Promise.resolve(); } host.setAttribute('data-run', '1'); return new Promise((ok) => { end = { ok }; if (shown >= goal.length) { close(); return; } run(); setTimeout(() => { if (end && end.ok === ok) close(); }, 2600); }); },          // a page in the background gets its words too
    clear() { stop(); const e = end; end = null; goal = ''; far = []; shown = 0; src = []; x = last = 0; P.clear(); host.removeAttribute('data-run'); if (e) e.ok(); }, get busy() { return !!end || shown < goal.length; }, get md() { return goal; }, hurry() { if (end) close(); },
  };
}
