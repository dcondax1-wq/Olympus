/* FEW WORDS (owner 12-31: "And to much words on screen for it"): JARVIS is somebody you listen to, not a page you read.
 *   at rest     one line under the reactor. Tap it: why (he says it too). No clock, no date, no second copy of the same line
 *   an answer   one short line, big; its picture; the buttons that need his finger (Yes / No, Call 911, Open Spotify, Copy, the page he asked for). He says the rest out loud
 *               a thing he made to look at (a website, a map, a picture, a form) stays; a list in words waits behind More
 *   More        a tap on the line or on More: everything as before (the whole text, where it came from, Listen, Copy, next questions)
 * Off: Settings, "Few words on the screen" (localStorage 'jarvis.few' = '0'). The full text is always in the page (#ansa), this file only decides what is seen.
 * Test: tests/test_few_words.cjs */
import { shortOf } from '../jarvis/short.js?v=2';
const D = document, R = D.documentElement, $ = (id) => D.getElementById(id), box = $('ans'), words = $('ansa');
const on = () => { try { return localStorage.getItem('jarvis.few') !== '0'; } catch (e) { return true; } };

const few = D.createElement('div'); few.className = 'few';
const line = D.createElement('button'), more = D.createElement('button'), lab = D.createElement('span'); line.type = more.type = 'button'; line.className = 'few-l'; more.className = 'few-m'; lab.textContent = 'More';
more.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>'; more.prepend(lab); few.append(line, more); words.before(few);
const relay = () => dispatchEvent(new Event('resize'));
function open(v) { const w = box.dataset.open === '1'; box.dataset.open = v ? '1' : '0'; lab.textContent = v ? 'Less' : 'More'; more.setAttribute('aria-expanded', v ? 'true' : 'false'); line.setAttribute('aria-expanded', v ? 'true' : 'false'); if (w !== !!v) relay(); }
line.addEventListener('click', () => { if (!more.hidden) open(true); }); more.addEventListener('click', () => open(box.dataset.open !== '1'));

/** every change of the answer's words sets the line again; while he still thinks the page looks as it always did */
function set() {
  if (!on() || box.dataset.busy === '1' || box.dataset.empty === '1' || box.dataset.rich) { box.dataset.few = '0'; return; }
  for (const o of box.querySelectorAll(':scope>.jobj')) o.toggleAttribute('data-show', !!o.querySelector('iframe,img,canvas,video,svg,input,textarea,select'));
  const s = shortOf(words.textContent), yn = box.querySelector(':scope>.jacts>.jno'); if (yn && words.textContent.trim().length < 900) { s.line = words.textContent.trim(); s.more = false; }          // a question that waits for his Yes stands there whole: he never says yes to half of it
  box.dataset.go = (/\b(?:tap|press|button|below)\b/i.test(words.textContent) || /^(?:(?:hey |ok )?jarvis,? |please |can you |could you )*(?:open|show|go to|take me|bring up|pull up)\b/i.test($('ansq').textContent.trim())) ? '1' : '0'; box.dataset.tap = $('ansLinks').children.length ? box.dataset.go : '0';          // "tap it" and nothing to tap: never again (EXAM, 01-01)
  box.dataset.few = s.line ? '1' : '0'; line.textContent = s.line; line.dataset.long = s.line.length > 150 ? '2' : s.line.length > 46 ? '1' : '0'; more.hidden = !s.more && !box.querySelector(':scope>.jnext:not([hidden]),:scope>.jhow:not([hidden]),:scope>.jpap,:scope>.jobj:not([data-show]),:scope>#fix:not([hidden])') && !($('ansLinks').children.length && box.dataset.danger !== '1');
}
let t = 0, was = ''; const soon = () => { clearTimeout(t); t = setTimeout(() => { set(); const k = [box.dataset.few, line.textContent, more.hidden].join('|'); if (k !== was) { was = k; if (box.dataset.empty !== '1') relay(); } }, 0); };          // the page measures again only when something really changed: a room that rests stays asleep
new MutationObserver(soon).observe(words, { childList: true, characterData: true, subtree: true });
new MutationObserver(soon).observe(box, { attributes: true, attributeFilter: ['data-busy', 'data-empty', 'data-danger', 'data-rich'], childList: true });
addEventListener('jarvis:ask', () => { open(false); box.dataset.heard = '0'; }); addEventListener('jarvis:reply', soon);

/** how far his voice is loaded is nobody's business; that it did not come is, once he waits for an answer */
{ const v = D.querySelector('.vload'), f = () => { v.dataset.bad = /\bno voice|not\b/i.test(v.textContent) ? '1' : '0'; }; if (v) { new MutationObserver(f).observe(v, { childList: true, characterData: true, subtree: true }); f(); } }

/** a small remark over the field is read once, then it goes; one that asks for his finger stays */
{ const v = $('vhint'); let k = 0; if (v) new MutationObserver(() => { clearTimeout(k); v.style.opacity = ''; if (!v.hidden && on() && !/press|tap|allow|settings|permission|send/i.test(v.textContent)) k = setTimeout(() => { if (on() && (R.dataset.jm === 'home' || box.dataset.rich === 'sheet')) { v.hidden = true; relay(); } }, 5000); }).observe(v, { childList: true, characterData: true, subtree: true, attributes: true, attributeFilter: ['hidden'] }); }

/** at rest: the notice at the edge is not a second copy of the line in the middle */
const bare = (x) => String(x || '').toLowerCase().replace(/[^a-z0-9$]+/g, ' ').trim();
function same() { const e = $('jedge'), l = $('jline'); if (!e || !l) return; const a = bare(l.textContent), n = [...e.querySelectorAll('.jn-t>b')].map((b) => bare(b.textContent)); e.dataset.same = n.length && n.every((x) => x === a) ? '1' : '0'; }
{ const o = new MutationObserver(same), e = $('jedge'), l = $('jline'); if (e) o.observe(e, { childList: true, subtree: true, characterData: true }); if (l) o.observe(l, { childList: true, characterData: true, subtree: true }); same(); }

/** "Full screen: Share, then Add to Home Screen" was read the first two times */
try { const k = 'jarvis.a2hs.seen', n = +(localStorage.getItem(k) || 0); if (n >= 2) { const f = () => { const h = $('a2hs'); if (h) h.dataset.late = '1'; }; f(); setTimeout(f, 1500); } else localStorage.setItem(k, String(n + 1)); } catch (e) { /* shown as before */ }

/** the switch in Settings */
const lb = D.createElement('label'), tick = D.createElement('input'), txt = D.createElement('span'); lb.className = 'jsw'; tick.type = 'checkbox'; tick.id = 'fewOn'; tick.checked = on(); txt.textContent = 'Few words on the screen. JARVIS says the rest.'; lb.append(tick, txt);
{ const s = $('setBox'), h = s && s.querySelector('summary'); if (h) h.after(lb); }
/** October 7 is his screen (01-01), on a computer and on a phone; who picked the new one finds the way back here */
{ const l2 = lb.cloneNode(true), t2 = l2.querySelector('input'); t2.id = 'octT'; t2.checked = !!R.dataset.oct; l2.querySelector('span').textContent = 'The screen of October 7'; lb.after(l2); t2.addEventListener('change', () => { try { localStorage.setItem('jarvis.pc', t2.checked ? 'october' : 'new'); } catch (e) { /* this visit only */ } const u = new URL(location.href); u.searchParams.delete('pc'); u.searchParams.delete('ask'); location.replace(u); });
  const l3 = lb.cloneNode(true), t3 = l3.querySelector('input'); t3.id = 'motT'; t3.checked = !(window.OlyMotion && window.OlyMotion.still); l3.querySelector('span').textContent = 'Everything moves'; l2.after(l3); t3.addEventListener('change', () => { if (window.OlyMotion) window.OlyMotion.set(!t3.checked); }); }
function apply() { R.dataset.few = on() ? '1' : '0'; dispatchEvent(new Event('jarvis:few')); set(); same(); relay(); }
tick.addEventListener('change', () => { try { localStorage.setItem('jarvis.few', tick.checked ? '1' : '0'); } catch (e) { /* this visit only */ } apply(); });
window.JFEW = { open, get line() { return line.textContent; }, get on() { return on(); } };
apply();
