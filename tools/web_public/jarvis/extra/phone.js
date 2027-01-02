// PHONE: the apps on his iPhone. Rules: ./index.js. Big part: ../apps60/phone.js (loaded after the page is up, on a phone only). Siri's door: ../apps60/siri.js. Facts and sources: apps60/PHONE.md.
//   "open Spotify, set a timer for 10 minutes and open Maps", "work mode", "open nike's website", "what can you do here": ../apps60/many.js (also on a computer)
//   "open Spotify", "put on some Drake", "take me to the gym", "Uber home", "search TikTok for ...", "my liked songs", "use Waze for directions", "open the Hevy app"
// An iPhone lets a page open an app only inside his own tap. So what he sends with his finger is read before anything else, in the tap itself; what he says out loud gets one big button.
import { later } from '../later.js';
const iphone = (w) => { const n = w.navigator || {}; return /iPad|iPhone|iPod|Android/.test(n.userAgent || '') || (/Macintosh/.test(n.userAgent || '') && (n.maxTouchPoints || 0) > 1); };
const box = (w) => { try { return w.localStorage; } catch (e) { return undefined; } };
/** the page has one phone part: act.js starts it before the engine is awake, the teams' list takes the same one */
let shared = null; export const early = () => (shared || create({})).load();
export function create(o = {}) {
  if (shared && o.win === undefined && o.phone === undefined) { shared.os(o.OS, o.ask); return shared; }
  const win = o.win !== undefined ? o.win : typeof window !== 'undefined' && window.document ? window : null, here = o.phone !== undefined ? !!o.phone : !!win && iphone(win); let P = null, L = null, OS = o.OS || null, ask = o.ask || null;
  // on a computer's JARVIS page: "open YouTube and search lofi". Where his Mac or PC can do it itself (the local Olympus, a paired Mac), a spoken wish is theirs; a typed one opens in the key press
  const desk = !here && o.phone === undefined && !!win && !!win.document.getElementById('ask'), on = here || desk, handy = () => { try { return !!((OS && OS.phone === false) || win.OLYMPUS_KEY || (win.JMAC && win.JMAC.near && win.JMAC.near())); } catch (e) { return false; } };
  const load = () => L || (L = Promise.all([import('../apps60/phone.js'), import('../apps60/recipes.js').catch(() => null)]).then(([m, r]) => { P = m.createPhone({ win, device: here ? 'phone' : 'computer', storage: o.storage || (win && box(win)), now: o.now, launcher: o.launcher, helper: () => desk && handy(), ask: () => ask, recipe: r && r.recipe }); wire(); return P; }).catch(() => { L = null; return null; }));
  /** the one list every mind uses (../hands.js); it may arrive later than this file */
  let handed = false; const hands = () => { const H = globalThis.JHANDS; if (handed || !P || !H || typeof H.add !== 'function') return; handed = true; for (const t of P.tools(() => here)) H.add({ ...t, team: 'phone' }); };
  function wire() {
    hands(); if (!win) return; P.owns = (t) => !minds(t) && (!(desk && handy()) || P.many.takes(t)) && P.takes(t); win.JPHONE = P;          // owns = no AI has to be asked first
    if (win.JPHONE_WIRED) return; win.JPHONE_WIRED = true;
    // his finger on "send": the app opens in that very tap. Everything else goes its usual way
    win.addEventListener('submit', (e) => {
      const f = e.target, q = f && f.id === 'ask' && f.querySelector('#q'), J = win.JPAGE, t = q ? q.value.trim() : ''; if (!t || !J || !J.show || (win.JASK && win.JASK.pics && win.JASK.pics.length)) return;
      const S = win.JARVIS_SMART; if ((S && S.refuses && S.refuses(t)) || minds(t)) return; const r = P.press(t); if (!r) return;
      e.preventDefault(); e.stopImmediatePropagation(); q.value = ''; q.blur(); if (J.unhand) J.unhand(); J.show(t, null, false);
    }, true);
    win.addEventListener('jarvis:ask', () => { if (P.go.hide) P.go.hide(); });
  }
  if (on && win && !o.still) { const soon = () => (win.requestIdleCallback ? win.requestIdleCallback(() => load(), { timeout: 1500 }) : win.setTimeout(load, 700)); if (desk) { const q = win.document.getElementById('q'), typed = () => load(); if (q) { q.addEventListener('focus', typed, { once: true }); q.addEventListener('input', typed, { once: true }); if (win.document.activeElement === q) soon(); } later(load); }          // a computer: the 14 files come when he is in the field (long before he presses Enter), or when the page is quiet
    else if (win.document.readyState === 'complete') soon(); else win.addEventListener('load', soon, { once: true });
    if (here && /^#(?:k=[\w-]{6,40}&)?say=/.test(win.location.hash)) import('../apps60/siri.js').then((m) => m.open({ win, storage: box(win) })).catch(() => {}); }
  const hear = async (text, op) => { if (!on || (op && op.images && op.images.length)) return null; const S = win && win.JARVIS_SMART; if (S && S.refuses && S.refuses(text)) return null; const X = P || (await load()); if (!X || (desk && handy() && !X.pressed(text) && !X.many.takes(text))) return null; hands(); return X.hear(text, op && op.exact ? { dry: true } : undefined); };
  /** "google ...", "look up ...": with a key the AI looks it up and answers; without one, or when it is silent, the page opens here */
  const minds = (t) => { try { const S = win && win.JARVIS_SMART, w = P && P.read(t); if (w && w.app && !w.star && w.app !== 'google') return false;          // "look up Drake on Spotify" names the app: that one
    return !!(S && S.whole && (S.status().smart || {}).active && S.whole(t)); } catch (e) { return false; } };
  // first: before anybody cuts "open Spotify and play Drake" into two jobs or rewords a title. The reader is strict, so everything else goes on as always
  const me = { hear, first: (t, op) => (op && op.exact ? null : minds(t) ? null : hear(t, op)), sure: (t) => !!(on && P && (!(desk && handy()) || P.many.takes(t)) && P.takes(t)), note(text, r) { if (P) P.note(text, r); }, load, os(x, f) { if (x) OS = x; if (f) ask = f; } }; if (win && o.win === undefined && o.phone === undefined) shared = me; return me;
}
