/* JARVIS SPEAKS FIRST (12-30): puts ../jarvis/notice.js on the JARVIS page. Loaded by jarvis-thread.js; no look of its own, the words stand in the page's own line.
 *   looks     when the page opens, when he comes back to it, every five minutes. Nothing worth saying = nothing happens
 *   shows     through J.watch.speak(), which jarvis-home.js already draws: one voice, never two. What notice.js says wins; the old watch still says the rest (a week that is ready, a big move)
 *   fires     'jarvis:notice' on window, detail { id, kind, text, why, do, ask, level, private } for the best one, once a day for each (and null when he waved it away)
 *   says it   aloud once, only when his voice is on, the hour is not quiet, he has touched the page and nobody talks. The morning's own sentence (jarvis-hello.js) goes first
 *   learns    after an answer, what he said in passing goes to the memory on this phone (recall.js observe). Never private things, never to anybody
 *   one memory  what the engine keeps ("remember that ...") and My memory hold the same lines (../jarvis/told.js)
 * window.JNOTICE = { list(), look(), notNow(), mute(kind) }.       Test: tests/test_n1230_page.cjs */
import { sayOf } from '../jarvis/notice.js?v=2';
import { oneMemory } from '../jarvis/told.js?v=1';
const D = document, W = window, SAME = /^(?:clock|silent|payout|bill|event)\b/;                    // what both could say: notice.js says it
let N = null, R = null, list = [], fired = new Set(), waits = false, asked = '', looking = null, spoke = false, at = 0, best = null;
const J = () => W.JARVIS_SMART, day = () => new Date().toLocaleDateString('en-CA');
const helloFirst = () => { try { return !!W.JHELLO && localStorage.getItem('jarvis.hello') !== day(); } catch (e) { return false; } };
const quiet = () => { const a = D.getElementById('ans'), h = W.__jhud; return !D.hidden && (!h || h.state === 'idle') && (!a || a.dataset.empty !== '0') && !(W.JVOICE && W.JVOICE.hearing) && !D.querySelector('dialog[open]'); };
const tellAll = (x) => W.dispatchEvent(new CustomEvent('jarvis:notice', { detail: x ? { id: x.id, key: `${x.id}|${x.sig}|${day()}`, kind: x.kind, text: x.text, why: x.why, do: x.do, ask: x.ask, level: x.level, private: !!x.private } : null }));

async function boot() {
  for (let i = 0; i < 80 && !J(); i++) await new Promise((r) => setTimeout(r, 100)); const S = J(); if (!S) return null;
  // the page asks J.watch once, soon after it appears: it is wrapped at that very moment
  let w = S.watch || null; const wrap = (o) => (o && !o.byNotice ? Object.assign(Object.create(o), { byNotice: true, speak: async (x) => { const y = await look(); if (y) return asLine(y); const z = await o.speak(x); return z && !SAME.test(z.key) ? z : null; }, shown: (k) => (/^n:/.test(k) ? N && N.shown(k.slice(2)) : o.shown(k)), hush: (k) => (/^n:/.test(k) ? N && N.later(k.slice(2)) : o.hush(k)) }) : o);
  try { w = wrap(w); Object.defineProperty(S, 'watch', { configurable: true, enumerable: true, get: () => w, set: (v) => { w = wrap(v); } }); } catch (e) { /* the old watch speaks alone */ }
  await S.ready; R = S.vault && S.vault.recall; N = R && R.theDay ? R.theDay.notice : null; return N;
}
const ready = boot().catch(() => null);
const asLine = (y) => ({ key: 'n:' + y.id, kind: y.kind, line: y.text, why: [y.why, y.do].filter(Boolean).join(' '), ask: y.ask, label: 'Tell me more', say: sayOf(y), voice: true, private: y.private });
/** the best thing to say now, or null */
async function look() {
  if (looking) return looking; if (at && Date.now() - at < 240e3) return best;      // one thing at a time: the next one waits its four minutes
  looking = (async () => { await ready; if (!N) return null; await facts(); const l = await N.look(); const x = l[0] || null; list = l; at = Date.now(); best = x; if (x && !fired.has(x.id + x.sig)) { fired.add(x.id + x.sig); N.shown(x); tellAll(x); aloud(x); } return x || null; })().catch(() => null); const r = await looking; looking = null; return r;
}
/** bills told by voice, his payday and the last step toward a client live in the engine: asked only when it is already awake (never woken for this), for two seconds at most; else what it said last time counts */
let heard = 0, after = 0;
async function facts() { if (!W.OS || !W.OS.run || Date.now() - heard < 60e3) return; const p = W.OS.run('notice_facts', {}).then((r) => { if (r && r.ok && N.learn(r)) heard = Date.now(); }).catch(() => {}); await Promise.race([p, new Promise((r) => setTimeout(r, 2000))]); }
/** the engine wakes after the page: its facts are read then, and when nothing was worth saying before, he looks once more */
(async () => { await ready; for (let i = 0; i < 120 && !heard; i++) { if (N && W.OS) await facts(); if (!heard) await new Promise((r) => setTimeout(r, 1000)); } if (heard && !best) { at = 0; look(); } })();
function talk(x) { if (spoke || !quiet() || helloFirst() || !W.JPAGE || !W.JPAGE.speakOn() || !N.mayTalk()) return; spoke = true; W.JPAGE.say(sayOf(x)); }
/** once on a visit; an iPhone lets a page speak only after a touch, so then his first tap on an empty place says it */
function aloud(x) {
  if (spoke || /[?&](q|ask)=/.test(location.search)) return; const u = navigator.userActivation; if (u && u.hasBeenActive) { setTimeout(() => talk(x), 1200); return; } if (waits) return; waits = true;
  D.addEventListener('pointerup', (e) => { waits = false; if (e.target.closest && e.target.closest('a,button,input,textarea,select,summary,label,[role="button"],[contenteditable]')) { spoke = true; return; } if (helloFirst()) return; if (W.JPAGE) W.JPAGE.prime(); setTimeout(() => talk(x), 700); }, { once: true, capture: true });
}
addEventListener('jarvis:ask', (e) => { asked = String(typeof e.detail === 'string' ? e.detail : (e.detail && (e.detail.text || e.detail.q)) || ''); });
addEventListener('jarvis:reply', () => { if (N && W.OS) { heard = 0; clearTimeout(after); after = setTimeout(facts, 2500); } const t = asked;      /* a step or a bill he just told counts the next time he opens */ asked = ''; if (!t || !R || typeof R.observe !== 'function') return; try { if (R.observe(t).length) dispatchEvent(new Event('jarvis:learned')); } catch (e) { /* nothing kept */ }
  if (W.OS && R.mem && ABOUT.test(t)) oneMemory({ mem: R.mem, run: W.OS.run }).then((x) => { if (x && x.changed) dispatchEvent(new Event('jarvis:learned')); }).catch(() => {}); });
const ABOUT = /\b(?:remember|forget|undo|birthday|he|she|they|his|her|their|moved to)\b/i;      // sentences after which the engine may know a line more, or a line less
D.addEventListener('visibilitychange', () => { if (!D.hidden) look(); }); setInterval(() => { if (!D.hidden) look(); }, 300e3); setTimeout(look, 2500);
addEventListener('jarvis:notice:gone', (e) => { const id = String((e.detail && e.detail.id) || '').split('|')[0]; if (id && N) { N.later(id); if (best && best.id === id) best = null; } });      // waved away at the edge = not before tomorrow; for good = "stop telling me about ..."
W.JNOTICE = { list: () => list.slice(), look, notNow: () => { const x = list[0]; if (x && N) { N.later(x.id); best = null; tellAll(null); } return !!x; }, mute: (k) => (N ? N.mute(k) : '') };
