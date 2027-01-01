// JARVIS's engine when no computer serves this page: it starts inside the page (jarvis/pocket/), and JARVIS uses it exactly as on the Mac (jarvis-plus.js).
// 'olympus:os' (window event, detail = OS) says it is there. window.OS_LOAD = { part, text, up } while it wakes up.
import { pocket, hear } from '../../jarvis/pocket/pocket.js?v=13';
const W = window, tell = (d) => dispatchEvent(new CustomEvent('olympus:load', { detail: (W.OS_LOAD = { ...(W.OS_LOAD || {}), ...d }) }));
// What this phone cannot do itself (open an app, his folders, a check in a project) goes to his Mac when the two are paired (remote.js), and so does "... on my Mac". Its answer, its question and its
// mission stay with the Mac: a later yes or a look at that mission goes there too.
const MAC = /\b(?:on|from) (?:my|the) (?:mac|macbook)\b/i, far = new Set(), keep = (r) => { for (const x of [r && r.approval, r && r.mission && (r.mission.id || r.mission)]) if (typeof x === 'string') far.add(x); return r; };
const it = () => import('./remote.js?v=2');
async function mac(path, body, r) {
  const R = await it(), s = R.state(); if (!s.paired) return r ? { ...r, say: `${r.say} Pair this phone with your Mac once, and I do it there from here: say "pair my phone" on the Mac.` } : null;
  const M = await R.remote(); if (!M) return r ? { ...r, say: `That needs your ${s.mac || 'Mac'}, and it is not answering now. Is it on, with Olympus open?` } : { ok: false, off: true, say: `Your ${s.mac || 'Mac'} is not answering. Is it on, with Olympus open?` };
  const a = keep(await M.post(path, body)); return { ...a, from: `Your ${s.mac || 'Mac'}`, private: true, far: true };
}
function reach(OS) {
  const post = OS.post, get = OS.get, go = async (path, body, words) => {
    if (words && MAC.test(words)) { const a = await mac(path, { ...body, ...(body.text ? { text: words.replace(MAC, '').replace(/\s+/g, ' ').trim() } : {}) }); if (a) return a; }
    const r = await post(path, body); return r && r.mac ? mac(path, body, r) : r;
  };
  OS.say = (text) => go('say', { text }, text); OS.run = (tool, args) => go('run', { tool, args: args || {} });
  OS.post = (path, body) => (body && far.has(body.id) ? mac(path, body) : post(path, body));
  OS.get = (path) => { const m = /^(?:live\?id=|record\/)(\w+)/.exec(path); return m && far.has(m[1]) ? it().then((R) => R.remote()).then((M) => (M ? M.get(path) : get(path))) : get(path); };
  let last = 0; const same = async () => { if (document.hidden || Date.now() - last < 300000) return; last = Date.now(); try { const R = await it(); if (R.state().paired) await R.sync(OS); } catch (e) { /* the next time */ } };
  setTimeout(same, 4000); document.addEventListener('visibilitychange', same);
}
/** asked in the first seconds, while the engine still wakes up: what the page cannot answer by itself waits for the engine instead of ending in "that is not in your files" */
// what has to be KEPT (a note, an idea, a reminder, money spent) or stands in his own records never gets a guess from the page: it waits for the engine (12-31: an idea said four seconds after opening was answered from the research notes and lost)
export const KEEP = /^\W*(?:(?:hey|ok|okay|yo|please|jarvis|can you|could you|and|so)[, ]+)*(?:call|ring|dial|redial|hang up|face ?time|text|message|dm|save|note|jot|write (?:this|that|it )?down|write down|remember|remind|don'?t let me forget|add|put|log|track|idea|i (?:have|had|got|just had) an? \w*\s?idea|new (?:idea|task|note|habit|goal)|my (?:goal|rent|bill)|i (?:spent|paid|owe|made|earned|blew|got paid)|\w+ (?:owes|owe) me|practi[cs]e|i want to practi[cs]e|should i (?:start|sell|make|open|do|try|build|launch))\b|\b(?:my|the) (?:\w+ )?(?:ideas?|notes?|lists?|tasks?|to-?dos?|reminders?|bills?|goals?|habits?)\b/i;
let up; const awake = new Promise((ok) => { up = ok; });
async function early() {
  const plusFile = import('./jarvis-plus.js?v=22'), J = W.JARVIS_SMART || await new Promise((ok) => addEventListener('jarvis:smart', () => ok(W.JARVIS_SMART), { once: true })); if (J.plus || W.OS) return; const was = J.ask;
  J.ask = async (t, op = {}) => { const hold = KEEP.test(String(t || '')), p = hold ? null : await was.call(J, t, op); if (!hold && !(await plusFile).GAVE_UP(String(t || ''), p)) return p; const s = 'Waking up, a few seconds'; dispatchEvent(new CustomEvent('jarvis:step', { detail: { text: s } })); go(); const plus = await Promise.race([awake, new Promise((ok) => setTimeout(ok, 30000))]); return plus ? J.ask(t, op) : p || was.call(J, t, op); };          // awake: the whole JARVIS hears it, reader and ideas too, not only the engine
  J.asleep = () => { J.ask = was; delete J.asleep; };
}
let began = null; const go = () => began || (began = start());
async function start() {
  if (W.OLYMPUS_KEY || W.OS) return; hear((m) => { if (m.ev === 'load') tell({ part: m.part, text: m.text }); if (m.ev === 'up') tell({ part: 1, up: true, ms: m.ms, from: m.from, laps: m.laps }); if (m.ev === 'kept') kept(true); });
  const OS = await pocket(); if (!OS) { tell({ part: 1, off: true }); up(null); return; }
  reach(OS); W.OS = OS; dispatchEvent(new CustomEvent('olympus:os', { detail: OS })); const m = await import('./jarvis-plus.js?v=22'), J = W.JARVIS_SMART; if (J && J.asleep) J.asleep(); up(await m.mount(W.JHOME, OS));
}
/* When: the engine works in its own thread, so it does not hold up the picture. Kept on this phone already (pocket/worker.js: the picture of itself) = at once, it is there in about a second and asks the
 * network for nothing. The very first time it is 6 MB: the page comes first */
function kept(yes) { try { if (yes) localStorage.setItem('jarvis.engine', '1'); return localStorage.getItem('jarvis.engine') === '1'; } catch (e) { return false; } }
const idle = () => (W.requestIdleCallback ? requestIdleCallback(go, { timeout: 400 }) : setTimeout(go, 600));
const soon = () => { const R = W.JREADY; Promise.race([R ? R.ready : null, new Promise((ok) => setTimeout(ok, 2500))]).then(idle, idle); };      // his own files (0.3 MB) before the engine's 6 MB: they answer most questions
let begun = false; const first = () => { if (!begun) { begun = true; soon(); } };
if (!W.OLYMPUS_KEY && !W.OS) early().catch(() => {});          // from the first moment, not only once the engine starts
/** the picture of the engine is here but its mark is not (the page was closed in the second it was written): it wakes at once all the same */
const there = async () => { try { if (W.caches && await caches.has('olympus-engine-v1')) { const k = await (await caches.open('olympus-engine-v1')).keys(); return k.some((r) => /\/kept\/image/.test(decodeURIComponent(r.url))); } } catch (e) { /* the first time */ } return false; };
if (!kept()) there().then((y) => { if (y) go(); });
if (kept()) go(); else if (W.JREADY || document.readyState === 'complete') first(); else { addEventListener('load', first, { once: true }); setTimeout(first, 3000); }      // "load" waits for the letters from Google: on a bad signal that is 20 seconds
