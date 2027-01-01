/* THE FIRST SENTENCE OF THE MORNING (core/hello.py, GET hello): one true sentence out of his own day stands over the reactor instead of the plain line, the rest under it.
 *   read      when the engine is there, when he comes back to the page, every five minutes. Nothing to say (nothing due, or it is past noon) = the page stays as it is
 *   said      aloud once a day, and only when his voice is on, he looks at the page and nobody talks. A browser lets a page speak only after a touch: then his first tap on
 *             an empty place says it; a tap that starts something (a question, the microphone, a room) does not, the words stand there anyway
 * window.JHELLO = { line, say, sub, items } | null, event 'jarvis:hello' (jarvis-home.js draws it).       Test: tests/catalog/test_hello.cjs */
import { safe } from '../jarvis/now.js?v=12';
const D = document, W = window, KEY = 'jarvis.hello', day = () => new Date().toLocaleDateString('en-CA'), done = (v) => { try { if (v) localStorage.setItem(KEY, day()); return localStorage.getItem(KEY) === day(); } catch (e) { return !!v; } };
const quiet = () => { const a = D.getElementById('ans'), h = W.__jhud; return !D.hidden && (!h || h.state === 'idle') && (!a || a.dataset.empty !== '0') && !(W.JVOICE && W.JVOICE.hearing); }, asked = /[?&](q|ask)=/.test(location.search);
let last = null, waits = false, busy = false;

function tell() { const G = W.JHELLO; if (!G || done() || !quiet() || !W.JPAGE || !W.JPAGE.speakOn()) return; done(true); W.JPAGE.say(G.say); }
function voice() {
  if (done() || asked) return; const u = navigator.userActivation; if (u && u.hasBeenActive) return tell(); if (waits) return; waits = true;
  D.addEventListener('pointerup', (e) => { waits = false; if (e.target.closest && e.target.closest('a,button,input,textarea,select,summary,[role="button"],[contenteditable]')) return void done(true); if (W.JPAGE) W.JPAGE.prime(); setTimeout(tell, 700); }, { once: true, capture: true });
}
async function read() {
  if (busy || !W.OS || D.hidden) return; busy = true;
  try { const r = await W.OS.get('hello').catch(() => undefined); if (r === undefined) return; const line = r && r.say ? safe(r.say).trim() : ''; const key = line + '|' + (r && r.sub || ''); if (key === last) return; last = key;
    W.JHELLO = line ? { line: line.replace(/(\d) ([AP]M)\b/g, '$1\u00a0$2'), say: line, sub: safe(r.sub || '').trim(), items: r.items || [] } : null; W.dispatchEvent(new Event('jarvis:hello')); if (line) voice(); } finally { busy = false; }
}
W.addEventListener('olympus:os', read); D.addEventListener('visibilitychange', read); setInterval(read, 300e3); read();
