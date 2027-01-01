// HIS OWN PANELS AND HIS COLOUR, THE MOMENT THE PAGE OPENS (MAKE, 2027-01-01). The engine and the mind may need seconds to wake; what he made stands there before them and its buttons work.
//   boot(W) -> the one screen of this page (kept as W.JMADE): { store, screen() -> drawn, show(id), feeds(), hooks }          called twice = the same one
//     hooks { ask(thing) -> text, press(thing) }      make.js puts the real ones in when it is there; before that a button says its sentence in the page's own field, which wakes everything
// The page: try { if (localStorage.getItem('olympus.made')) import('../jarvis/make/boot.js?v=1').then((m) => m.boot()); } catch (e) {}          nothing made = nothing is fetched
import { createStore } from './store.js';
import { wear } from './look.js';

export function boot(W = globalThis, stored) {
  if (W.JMADE && !stored) return W.JMADE; const store = stored || createStore(), D = W.document, page = !!(D && D.createElement); let drawing = null, feed = null;
  const field = (s) => { const q = D && D.getElementById('q'), f = D && D.getElementById('ask'); if (!q || !f || !f.requestSubmit) return false; q.value = s; f.requestSubmit(); return true; };
  const hooks = { ask: async (t) => t.last || '', press: (t) => field(t.steps.length === 1 ? t.steps[0] : `press the ${t.title} button`) }, feeds = () => (feed = feed || import('./feeds.js').then((m) => m.createFeeds({})).catch(() => { feed = null; return null; }));
  const line = (t) => { const l = D.getElementById('jline'); if (l && t) l.textContent = t; };
  /** draw.js is fetched the first time there is something to draw, and never before */
  function screen() {
    if (!page) return Promise.resolve(null); const d = store.doc(); wear(d.look, W); if (!d.things.length && !drawing) return Promise.resolve(null);
    return (drawing = drawing || Promise.all([import('./draw.js'), feeds(), import('./frame.js'), import('./formula.js')]).then(([m, f, frame, formula]) => m.createDraw({ store, feeds: f, frame, formula, W, say: line, answer: (t, o) => hooks.ask(t, o), steps: (t) => hooks.press(t) })).catch(() => { drawing = null; return null; })).then((x) => { if (x) x.draw(); return x; });
  }
  /* the phone: an answer takes the panels off the screen. The one he just spoke of stays, between the core and the words, until he asks the next thing (make.css, [data-mkhot]) */
  const R = D && D.documentElement, sit = () => { const t = Math.min(...['ans', 'ansX'].map((i) => D.getElementById(i)).filter((e) => e && e.offsetHeight).map((e) => e.getBoundingClientRect().top)); const v = `${Math.round(W.innerHeight - t + 8)}px`; if (t > 0 && t < 9999 && R.style.getPropertyValue('--mkb') !== v) R.style.setProperty('--mkb', v); }; let eye = null;
  function hot(id) { if (!page || R.dataset.oct !== 'p') return; for (const e of D.querySelectorAll('.mk-hot')) e.classList.remove('mk-hot'); const n = id && [...D.querySelectorAll('#octmade .mkp')].find((e) => e.dataset.id === id); R.toggleAttribute('data-mkhot', !!n); if (eye) { eye.disconnect(); eye = null; } if (n) { n.classList.add('mk-hot'); sit(); for (const ms of [150, 600, 1500]) setTimeout(sit, ms); if (W.MutationObserver) { eye = new W.MutationObserver(() => W.requestAnimationFrame(sit)); eye.observe(R, { attributes: true, attributeFilter: ['style', 'data-plain', 'data-jm'] }); } } }          // the page lays its words out again now and then (jarvis-home.js lay()): the panel moves with them
  if (page && W.addEventListener) { W.addEventListener('jarvis:ask', () => hot('')); W.addEventListener('jarvis:reply', () => { if (R.hasAttribute('data-mkhot')) for (const ms of [0, 120, 500, 1200]) setTimeout(sit, ms); }); W.addEventListener('resize', () => { if (R.hasAttribute('data-mkhot')) sit(); }); }
  const show = (id) => screen().then((x) => { if (x && id) { x.flash(id); hot(id); } else hot(''); }).catch(() => {});
  const S = { store, screen, show, feeds, hooks, field }; if (!stored) W.JMADE = S;
  if (page) { let n = 0; const at = () => (D.getElementById('oct') || !D.documentElement.dataset.oct || n++ > 60 ? screen() : setTimeout(at, 120)); at(); if (W.addEventListener) { W.addEventListener('olympus:made', screen); W.addEventListener('storage', (e) => { if (e.key === 'olympus.made') screen(); }); } }
  return S;
}
