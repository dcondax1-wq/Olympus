/* THE JARVIS PAGE'S VOICE AND EARS (2026-12-30). more.html asks and shows; this file speaks and listens.
 *   his voice    ../jarvis/say.js, the one way anything here is said. The sentence he is reading turns white in the answer; Pause, Back and Next stand over the field
 *   the mic      tap = one question (the phone's own dictation). Hold it, or hold the space bar while no field has the cursor = he hears only while it is held
 *                Words still being worked out are gray, sure ones white. Touch them while he listens: they wait in the field, are corrected there, and only that text is asked
 *   "Dictate"    "dictate a client update": the words stay through every pause, in a box he can edit. Nothing is kept until he taps Save
 *   the meter    the thin silver line in the field is the real microphone. Where a phone gives no loudness there is no line: it is never made up
 *   the house    "lights off", "movie night", "play something calm": his own Shortcuts on the iPhone or the Mac (../jarvis/anywhere-house.js); the first time one sentence says what to make
 *   "Hey JARVIS" "listen for hey JARVIS": off until he says it, a sign stands on the page while it is on, nothing is heard when the page is hidden (../jarvis/anywhere-wake.js)
 *   his words    "slower", "pause", "skip this", "say that again", "use my headset", "stop reading and answer my question" are done here at once, typed or spoken
 * window.JVOICE = what this file exports. Tests: tests/catalog/test_voice.cjs (a pretend microphone and a pretend voice), tests/test_say.cjs */
import { EAR } from '../jarvis/ear-state.js?v=1';
import * as V from '../jarvis/say.js';
import { voiceCommand, isIOS, isHail, PATIENCE } from '../jarvis/voice-mode1.js';
import { createMic, pickDevice } from '../jarvis/voice-engines.js';
import { createHouse } from '../jarvis/anywhere-house.js?v=2';
import * as DO from '../jarvis/anywhere-do.js?v=2';
import { wants as rambles, ends, sort, told, keeper, keepIt, card as heapCard } from '../jarvis/ramble.js?v=1';
const D = document, $ = (id) => D.getElementById(id), mic = $('mic'), hint = $('vhint'), field = $('q'), answer = $('ansa'), H = () => window.__jhud;
const el = (tag, cls, text) => { const e = D.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }, btn = (text, fn, cls) => { const b = el('button', cls, text); b.type = 'button'; b.addEventListener('click', fn); return b; };
const tell = (name, detail) => dispatchEvent(new CustomEvent('jarvis:' + name, { detail })), SR = window.SpeechRecognition || window.webkitSpeechRecognition, IOS = isIOS(navigator.userAgent, navigator.maxTouchPoints);
let asked = 0; addEventListener('jarvis:ask', () => { asked += 1; });
let ask = () => {}, rec = null, last = null, ENDS = null; import('../jarvis/live/endings.js?v=1').then((m) => { ENDS = m; }, () => { /* then a question ends where the phone says so */ });
export const note = (t) => { hint.textContent = t || ''; hint.hidden = !t; };
D.head.append(el('style', '', `
.jvo{display:flex;gap:4px 14px;align-items:center;flex-wrap:wrap;pointer-events:auto}.jvo[hidden]{display:none}[data-hs="jarvis"] .hs .jvo button,.jvo button{min-width:44px;min-height:44px;padding:0;text-align:left;background:none;border:0;color:var(--hs-ink2);font:600 17px/1.2 var(--hs-font);cursor:pointer}[data-hs="jarvis"] .hs .jvo button:active{color:var(--hs-acc)}
.jvo p{flex-basis:100%;margin:0;font:500 17px/1.35 var(--hs-font);color:#FFF}.jvo p:empty{display:none}.rm-dock>.jvo{margin:0 var(--hs-gut)}.jcap .jvo{justify-content:center;margin-top:4px}
#ansa[data-reading],#ansa[data-reading] *{color:#8E93A8!important}::highlight(jarvis-now){color:#FFF}
#jline .mid{color:#8E93A8}#jhud[data-state="listening"] #jline{cursor:text;pointer-events:auto}
#mic{touch-action:manipulation;-webkit-touch-callout:none;-webkit-user-select:none;user-select:none}
.vmeter{position:absolute;left:20px;right:20px;bottom:5px;height:2px;border-radius:1px;background:linear-gradient(90deg,#8F96A8,#F4F6FA);transform:scaleX(0);transform-origin:0 50%;pointer-events:none}.vmeter[hidden]{display:none}
.vload{font-variant-numeric:tabular-nums}
.vdict{margin:0 var(--hs-gut);padding:14px 16px 6px;border-radius:16px;background:#080610;box-shadow:inset 0 0 0 1px var(--hs-line);pointer-events:auto}.vdict[hidden]{display:none}.vdict label{font:600 17px/1.2 var(--hs-font);color:var(--hs-ink2)}
.vdict textarea{display:block;width:100%;min-height:104px;max-height:34vh;margin-top:6px;padding:0;border:0;outline:0;resize:none;background:none;color:#FFF;font:500 18px/1.45 var(--hs-font)}.vdict i{display:block;min-height:1.4em;font:500 17px/1.4 var(--hs-font);font-style:normal;color:#8E93A8}
@media(max-width:899px){html:has(.vdict) :is(#jsay,#first,#pick,.jlt-in){display:none!important}}`));

/* ------------------------------------------------------------------ his voice */
const now = el('p'), hold = btn('Pause', () => { const h = V.current(); if (!h) return; if (h.paused()) h.resume(); else h.pause(); }), bar = el('div', 'jvo');
bar.hidden = true; bar.setAttribute('role', 'group'); bar.setAttribute('aria-label', 'While JARVIS reads'); bar.append(now, hold, btn('Back', () => { const h = V.current(); if (h) h.skip(-1); }), btn('Next', () => { const h = V.current(); if (h) h.skip(1); }));
/** the sentence he is reading, found in the answer on the screen whatever tags it stands in. false = the answer says it in other words */
function light(text) {
  const L = window.CSS && CSS.highlights; if (L) L.delete('jarvis-now'); delete answer.dataset.reading; if (!text || !L || !window.Highlight) return false;
  const walk = D.createTreeWalker(answer, NodeFilter.SHOW_TEXT), at = []; let all = '', n; while ((n = walk.nextNode())) for (let i = 0; i < n.data.length; i++) { const c = /\s/.test(n.data[i]) ? ' ' : n.data[i]; if (c === ' ' && all.endsWith(' ')) continue; all += c; at.push([n, i]); }
  const i = all.indexOf(text); if (i < 0) return false; const r = new Range(), a = at[i], b = at[i + text.length - 1]; r.setStart(a[0], a[1]); r.setEnd(b[0], b[1] + 1); L.set('jarvis-now', new Highlight(r)); answer.dataset.reading = '1'; return true;
}
addEventListener('jarvis:saying', (e) => {
  const d = e.detail, cap = !$('jcap').hidden, on = d.phase !== 'off'; if (on) { if (cap) $('jcap').append(bar); else load.before(bar); }
  if (bar.hidden !== !on) { bar.hidden = !on; dispatchEvent(new Event('resize')); } hold.textContent = d.phase === 'paused' ? 'Go on' : 'Pause';
  const lit = on && !cap && light(d.text); if (!on) light(''); now.textContent = on && !cap && !lit ? d.text : '';
});
/** say(words, { onsentence, onword, onstart, onend }) and the reactor, the captions, the buttons follow by themselves */
export function say(words, o) {
  const x = o || {}, plain = typeof words === 'string', of = asked, old = () => of !== asked && $('ans').dataset.busy === '1'; if (plain) last = { text: words };      // old = these words belong to the question before, and he is already working on the next one: the core goes on thinking (01-02)
  const h = V.say(words, { ...x, onstart() { if (H() && !rec && !old()) H().setState('speaking'); tell('voice', { on: true }); if (x.onstart) x.onstart(); },
    onend(r) { tell('voice', { on: false }); if (H() && !rec && !V.busy()) H().setState(old() ? 'thinking' : 'idle'); if (r.why === 'end') offer(); if (r.why === 'blocked') note(V.waiting() ? 'Tap an empty place and I say it.' : 'Tap once, then ask me again.'); else if (r.why === 'silent') note(x.lang && !/^en/i.test(x.lang) ? 'I speak English out loud. This answer is on the screen.' : V.progress().line ? 'My voice is still loading.' : 'No voice here yet.'); if (x.onend) x.onend(r); } });
  return h;
}
/* his full voice is 70 MB: asked once, after the first answer he heard in the quick one. "Get your full voice" and the Voice page do the same any time */
let want = null;
function offer(yes) {
  const p = V.progress(); if (want) { want.remove(); want = null; } if (yes) { V.fullVoice(true); note(p.big ? 'My full voice is already here.' : 'I am getting it. Stay on Wi-Fi until it is here.'); return; } if (!p.ask || p.asked) return;
  V.set({ full: 'no' }); want = el('div', 'jvo'); want.append(el('p', '', p.ask), btn('Get it', () => offer(true)), btn('Not now', () => { want.remove(); want = null; dispatchEvent(new Event('resize')); })); load.before(want); dispatchEvent(new Event('resize'));
}
export const hush = () => { V.stop(); tell('voice', { on: false }); }, isOn = V.isOn, unlock = V.unlock;
/* it comes by itself the first time he opens JARVIS: one line says how far it is, then never again */
const load = el('p', 'vhint vload'); load.hidden = true; load.setAttribute('aria-live', 'off'); hint.before(load);      // it counts: read when he goes there, never called out number by number
addEventListener('jarvis:voice-load', (e) => { const t = e.detail.line; load.textContent = t; if (load.hidden !== !t) { load.hidden = !t; dispatchEvent(new Event('resize')); } });
const begin = () => { const go = () => (window.requestIdleCallback || ((f) => setTimeout(f, 1200)))(() => { if (V.isOn()) V.ready(); }); Promise.race([window.JREADY && window.JREADY.ready, new Promise((ok) => setTimeout(ok, 5000))]).then(go, go); };      // his own numbers first, then the 2.5 MB of voice
 if (D.readyState === 'complete') begin(); else addEventListener('load', begin);
V.keepOpen();          // the first tap opens the speaker, and every later tap opens it again after a call or a locked screen (say.js does the listening)
addEventListener('jarvis:speaker', (e) => note(e.detail.line)); addEventListener('jarvis:mic', (e) => { if (e.detail.line) note(e.detail.line); });

/* ------------------------------------------------------------------ the meter: a real microphone or nothing */
const meter = el('i', 'vmeter'); meter.hidden = true; meter.setAttribute('aria-hidden', 'true'); $('ask').style.position = 'relative'; $('ask').append(meter); let ear = null, live = false; const pitch = new Float32Array(24);
const level = (v) => { meter.style.transform = `scaleX(${v.toFixed(3)})`; };
addEventListener('jarvis:level', (e) => { const d = e.detail, on = !d.est && (live || (!!window.JASK && window.JASK.open())); if (meter.hidden === on) meter.hidden = !on; level(on ? d.in : 0); });
const dark = () => { live = false; if (ear) ear.close(); ear = null; level(0); meter.hidden = true; };
async function lightUp() {                                              // an iPhone gives the microphone to one listener at a time: there the dictation has it, so no meter
  if (IOS || ear || !navigator.mediaDevices) return; const me = ear = createMic(); live = true; let v = 0;
  try { await me.open(V.context(), { lost: dark, sound(x, rate) { if (ear !== me) return; let s = 0; for (const y of x) s += y * y; const to = Math.max(0, Math.min(1, (20 * Math.log10(Math.sqrt(s / x.length) + 1e-9) + 52) / 40)); v += (to - v) * (to > v ? 0.6 : 0.2); tell('level', { in: +v.toFixed(3), out: 0, est: false, bands: V.bandsIn(x, rate || 48000, pitch) }); } }); if (ear !== me) me.close(); } catch (e) { if (ear === me) dark(); }
}

/* ------------------------------------------------------------------ his words */
const face = (on) => { mic.setAttribute('aria-pressed', on ? 'true' : 'false'); mic.setAttribute('aria-label', on ? 'Stop listening' : 'Talk to JARVIS'); if (H()) H().setState(on ? 'listening' : 'idle'); };
/** what he said so far: `sure` in white, `maybe` in gray */
export function words(sure, maybe) {
  if (!H() || !(sure || maybe)) return; H().heard((sure + ' ' + maybe).trim()); const s = el('span', '', sure ? sure + ' ' : ''); s.append(el('span', 'mid', maybe)); $('jline').replaceChildren(s);
}
/** the microphone off, now. What was half heard is thrown away and a late transcript finds nobody */
export function deaf() { const r = rec; rec = null; if (r) clearTimeout(r.endT); dark(); if (!r) return false; face(false); try { r.sr.abort(); } catch (e) { /* ended */ } return true; }
/** o.held = until he lets go; o.long(sure, maybe) = dictation: it goes on through every pause until deaf() */
export function listen(o) {
  const x = o || {}; deaf(); hush(); if (!SR) { note('Voice needs the phone\'s own dictation (Safari on the iPhone, Chrome or Edge on a computer). Type your question instead.'); return null; }
  if (V.isOn()) V.unlock(); const me = { long: !!x.long, sr: null, sure: '', heard: '', done: false, quiet: 0, endT: 0, finish: () => {} }, one = !x.held && !x.long; rec = me; note('');
  /** one question: it is over when the words stop changing, sooner after a whole sentence, later after one that hangs in the air (../jarvis/live/endings.js), whatever the phone calls final */
  const calm = () => { clearTimeout(me.endT); me.endT = setTimeout(() => { me.endT = 0; if (rec === me) { const r = me.sr; take(); stopIt(r); } }, IOS && isHail(me.heard) ? 650 : ENDS.patience(me.heard, PATIENCE)); };
  const take = () => { if (rec !== me) return; clearTimeout(me.endT); rec = null; dark(); face(false); const t = DO.fix(me.heard, learned()); if (x.long) x.long(me.heard, '', 'end'); else if (t) { field.value = ''; if (!command(t)) ask(t); } };
  const start = () => {
    const r = me.sr = new SR(); r.lang = navigator.language && /^[a-z]{2}-/i.test(navigator.language) ? navigator.language : 'en-US'; r.interimResults = true; r.continuous = !!(x.held || x.long); r.maxAlternatives = 1; const before = me.sure;
    r.onresult = (e) => {
      if (rec !== me || me.sr !== r) return; let sure = '', maybe = ''; for (let i = 0; i < e.results.length; i++) { const t = e.results[i][0].transcript.trim(); if (e.results[i].isFinal) sure += t + ' '; else maybe += t + ' '; }
      EAR.words(); me.sure = (before + ' ' + sure).replace(/\s+/g, ' ').trim(); maybe = maybe.replace(/\s+/g, ' ').trim(); const had = me.heard; me.heard = (me.sure + ' ' + maybe).trim().slice(0, x.long ? 60000 : 400); me.quiet = 0; if (H() && meter.hidden) H().hear();
      if (x.long) { x.long(me.sure, maybe); return; } field.value = me.heard; words(me.sure, maybe); if (x.held) return; if (ENDS && me.heard && (me.heard !== had || !me.endT)) calm(); if (sure && !maybe && (!ENDS || ENDS.ending(me.heard) === 'done' || voiceCommand(me.heard))) take(), stopIt(r);
    };
    r.onspeechstart = () => { if (H() && meter.hidden) H().hear(); };
    r.onerror = (e) => {
      const k = e && e.error; if (rec !== me || me.sr !== r || k === 'aborted' || (k === 'no-speech' && (x.long || x.held))) return;
      note(k === 'service-not-allowed' ? 'This phone does not let me write down your voice here. Tap the field and use the microphone on the keyboard.' : k === 'not-allowed' ? (x.held && IOS ? 'On this phone, tap the microphone instead of holding it.' : 'The microphone is blocked. Allow it for this site in the settings of the phone or the browser.') : k === 'no-speech' ? 'I did not hear anything. Tap the mic and speak.' : k === 'audio-capture' ? 'I don\'t find a microphone here. Type your question instead.' : 'Voice stopped. Tap the mic to try again.');
      if (x.long) { x.long(me.sure, '', k); return; } if (!me.heard) deaf();
    };
    r.onend = () => { if (rec !== me || me.sr !== r) return; if (one && me.endT && !me.done) { me.sure = me.heard; try { start(); } catch (e) { /* the clock goes on, and what he said is asked */ } return; } if ((x.long || x.held) && !me.done && me.quiet++ < 40) { if (x.long) { me.sure = me.heard; x.long(me.sure, ''); } else me.sure = me.heard; setTimeout(() => { if (rec === me && !me.done) try { start(); } catch (e) { take(); } }, 120); return; } take(); };
    EAR.opened(); if (EAR.ios) try { navigator.audioSession.type = 'auto'; } catch (e) { /* as it is */ } r.start();
  };
  const stopIt = (r) => { try { r.stop(); } catch (e) { /* ended */ } };
  /** he let go: a moment for the last word to arrive, then it is asked */
  me.finish = () => { if (rec !== me || me.done) return; me.done = true; stopIt(me.sr); setTimeout(take, me.heard && !x.held ? 600 : 1500); };
  try { start(); } catch (e) { rec = null; note('Voice could not start. Tap the mic to try again.'); return null; }
  if (!x.long) face(true); lightUp(); return me;
}
const other = () => !!window.JASK && window.JASK.open && window.JASK.open();   // "Keep talking" has the microphone (jarvis-ask.js)
let holdT = 0, held = null, skip = false;
mic.addEventListener('pointerdown', (e) => { clearTimeout(holdT); skip = false; if (other() || rec || e.button || e.pointerType === 'touch') return; holdT = setTimeout(() => { held = listen({ held: true }); skip = true; }, 380); });
const letGo = () => { clearTimeout(holdT); if (held) { const h = held; held = null; h.finish(); } }; addEventListener('pointerup', letGo); addEventListener('pointercancel', letGo); mic.addEventListener('contextmenu', (e) => { if (skip) e.preventDefault(); });
mic.addEventListener('click', () => { if (skip) { skip = false; return; } if (other()) return; if (rec) { const r = rec; if (r.heard) r.finish(); else { deaf(); note(''); } return; } listen(); });
/* the space bar is the microphone only when no field, button or window wants it */
let key = false; const free = () => { const a = D.activeElement; return (!a || a === D.body || a === D.documentElement) && !D.querySelector('dialog[open]') && !other(); };
addEventListener('keydown', (e) => { if (e.code === 'Escape' && rec) { deaf(); field.value = ''; note(''); return; } if (e.code !== 'Space' || e.ctrlKey || e.altKey || e.metaKey || e.shiftKey || e.defaultPrevented || !free()) return; e.preventDefault(); if (e.repeat || key || rec) return; key = true; held = listen({ held: true }); });
addEventListener('keyup', (e) => { if (e.code === 'Space' && key) { key = false; letGo(); } }); addEventListener('blur', () => { key = false; letGo(); }); D.addEventListener('visibilitychange', () => { if (D.hidden && rec) { if (rec.long && paper) paper.rest(); else deaf(); } });
/* a misheard name: touch the words, correct them in the field, send. Only what stands there is asked */
const fix = () => { if (!rec || rec.long) return; const t = rec.heard; deaf(); field.value = t; note(t ? 'Correct it, then send.' : ''); }; field.addEventListener('pointerdown', fix); field.addEventListener('focus', fix); $('jline').addEventListener('click', () => { if (rec) { fix(); field.focus(); } });
$('ask').addEventListener('submit', (e) => { const t = field.value.trim(); if (!t || (window.JASK && window.JASK.pics && window.JASK.pics.length) || !command(t)) return; e.preventDefault(); e.stopImmediatePropagation(); field.value = ''; }, true);

/* ------------------------------------------------------------------ dictation */
let paper = null, heap = null; const store = keeper();
/** free = the ramble: every pause starts a new line, "that's all" or Sort it turns the lines into a note, tasks and message drafts (../jarvis/ramble.js) */
function dictate(what, free) {
  if (paper) paper.close(); if (heap) { heap.el.remove(); heap = null; } const box = el('section', 'vdict'), name = what || 'note', label = el('label', '', free ? 'Talk as long as you like' : name[0].toUpperCase() + name.slice(1)), page = el('textarea'), soft = el('i'), row = el('div', 'jvo'); let on = false;
  page.id = 'vdict'; label.htmlFor = 'vdict'; page.setAttribute('autocapitalize', 'sentences'); page.placeholder = free ? 'Ideas, things to do, messages. Every pause is fine. Say "that\'s all" at the end.' : 'Talk. Every pause is fine.'; soft.setAttribute('aria-live', 'off');
  const lines = () => page.value.split(/\n+/).map((x) => x.trim()).filter(Boolean), keep = () => { if (!free) return; if (lines().length) store.keep(lines()); else store.clear(); };
  const go = btn('Pause', () => { if (on) rest(); else run(); }), close = () => { rest(); box.remove(); if (paper && paper.box === box) paper = null; dispatchEvent(new Event('resize')); };
  const rest = () => { if (!on) return; on = false; const half = soft.textContent; deaf(); if (free && half) add(half); soft.textContent = ''; go.textContent = 'Go on talking'; };
  const add = (t) => { const v = page.value.trim(), up = t[0].toUpperCase() + t.slice(1); page.value = !v ? up : free ? v + '\n' + up : v + (/[.!?]$/.test(v) ? ' ' + up : ' ' + t); page.scrollTop = 9e9; keep(); };
  const sorted = () => { rest(); const L = lines(), r = L.length ? sort(L) : null; if (!r) { note('There is nothing to sort yet. Talk or type, then tap Sort it.'); page.focus(); return; } close(); note(''); lay(r); };
  const keys = () => { note('Tap the box and use the microphone on your keyboard. Then tap Sort it.'); go.hidden = true; };          // the installed app on an iPhone has no dictation of its own
  const run = () => {                                                    // what he typed or corrected stays as it is: new words are only added behind it
    on = true; go.textContent = 'Pause'; let used = 0;
    if (!listen({ long(sure, maybe, bad) { if (!on) return; const t = sure.slice(used).trim(); used = sure.length; if (t && free && ends(t) && t.split(' ').length < 9) { soft.textContent = ''; sorted(); return; } if (t) add(t); soft.textContent = maybe; if (bad) { rest(); if (free && /not-allowed|audio-capture/.test(bad)) keys(); } } })) { rest(); if (free) keys(); }
  };
  page.addEventListener('input', keep);
  if (free) row.append(go, btn('Sort it', sorted), btn('Close', () => { close(); if (store.last()) note('Your words stay on this phone for three days. Open JARVIS again and they are here.'); }));
  else row.append(go, btn('Save', () => { const t = page.value.trim(); if (!t) { page.focus(); return; } close(); ask(`Make a note: ${name}: ${t}`); }), btn('Copy', (e) => { const b = e.currentTarget; navigator.clipboard.writeText(page.value).then(() => { b.textContent = 'Copied'; setTimeout(() => { b.textContent = 'Copy'; }, 1500); }, () => page.select()); }), btn('Close', close));
  box.append(label, page, soft, row); hint.before(box); paper = { box, page, close, rest }; run(); dispatchEvent(new Event('resize'));
}
/** the sorted things over the field, each with Keep and Drop; "keep all" or "drop the second task" works with the microphone too */
function lay(r) {
  const h = heap = heapCard(r, { save: (k, t) => keepIt(k, t), done: () => store.clear(), resize: () => dispatchEvent(new Event('resize')), close() { store.clear(); if (heap === h) heap = null; } });
  h.el.style.margin = '0 var(--hs-gut)'; hint.before(h.el); dispatchEvent(new Event('resize')); if (V.isOn()) V.say(told(r), { lights: true });
}
addEventListener('jarvis:talk', () => { if (paper && window.JLIVE_TALK && window.JLIVE_TALK.on) paper.rest(); });

/* ------------------------------------------------------------------ the house and "Hey JARVIS": true = done here */
const house = createHouse({ storage: safeBox() }), APPLE = IOS || /Macintosh/.test(navigator.userAgent), LEARN = 'jarvis.hear.v1'; let waker = null, card = null, wants = null;
function safeBox() { try { return localStorage; } catch (e) { return { getItem: () => null, setItem() {} }; } }
function learned() { try { return JSON.parse(safeBox().getItem(LEARN) || '{}'); } catch (e) { return {}; } }
/** one short line with its buttons, over the field; it goes away with the next question */
function plate(text, L) { if (card) card.remove(); card = null; if (text) { card = el('div', 'jvo'); card.setAttribute('role', 'status'); card.append(el('p', '', text), ...(L || [])); hint.before(card); } dispatchEvent(new Event('resize')); }
addEventListener('jarvis:reply', (e) => { plate(''); const t = e.detail && e.detail.text; if (t) last = { text: String(t) }; }); addEventListener('jarvis:words', (e) => { const d = e.detail || {}; if (d.who === 'jarvis' && d.done && !d.cut && d.text) last = { text: String(d.text) }; });          // "say that again" = the last answer, also one that was only shown
const jump = (href) => { (window.JARVIS_GO || ((h) => { location.href = h; }))(href); };
function homeward(r) {
  wants = r; const run = (x) => { house.made(x.name); homeward({ text: `Asking your phone: ${x.name}.`, say: `${x.name}.`, run: x.then, name: x.name }); };
  if (r.first) plate(r.text, [btn('Open Shortcuts', () => jump('shortcuts://create-shortcut')), btn('It is made, run it', () => run(r)), btn('Not now', () => { wants = null; plate(''); })]);
  else if (r.run) { plate(r.text, [btn(r.name === 'Maps' ? 'Open Maps' : 'Run again', () => jump(r.run)), ...(r.name === 'Maps' ? [] : [btn('It did not run', () => { house.unmade(r.name); plate(`Then the shortcut is missing or has another name. It must be called exactly "${r.name}".`, [btn('Open Shortcuts', () => jump('shortcuts://'))]); })])]); jump(r.run); } else plate(r.text);
  if (V.isOn()) V.say(r.say || r.text, { lights: true });
}
const wake = async () => waker || (waker = (await import('../jarvis/anywhere-wake.js?v=2')).createWake({ claps: () => import('./os/jarvis-plus.js').then((x) => x.claps),
  onWake(rest) { waker.held = true; if (rest) { if (!command(rest)) ask(rest); } else listen(); }, onState(s) { sign.hidden = !(s.on || (s.how && s.line)); sign.textContent = s.on ? 'I hear "Hey JARVIS". Stop' : 'Tap to listen again'; sign.dataset.off = s.on ? '' : '1'; if (!s.on && s.line) note(s.line); dispatchEvent(new Event('resize')); } }));
const sign = btn('', () => { if (near) { near(); note('I stopped listening for my name.'); } else if (sign.dataset.off) waker.again(); else { waker.off(); note('I stopped listening for my name.'); } }, 'rm-chip'); sign.style.cssText = 'margin:0 var(--hs-gut);align-self:flex-start;width:auto;pointer-events:auto'; sign.hidden = true; hint.before(sign);
/* the same ear for ten minutes after a talk that ended by itself (../jarvis/live/turns.js): the same sign while it is open, one tap shuts it */
let near = null; addEventListener('jarvis:standby', (e) => { const d = e.detail || {}; if (waker && waker.on) return; near = d.on ? d.off : null; sign.hidden = !d.on; sign.dataset.off = ''; sign.textContent = d.on ? 'I hear "Hey JARVIS". Stop' : ''; if (d.ask && d.line) plate(d.line, [btn('Listen', () => { d.allow(true); plate(''); note('From the next talk on.'); }), btn('No', () => { d.allow(false); plate(''); })]); dispatchEvent(new Event('resize')); });
async function turn(yes) { const w = await wake(); w.pause(); const s = await w.turn('word', yes); w.resume(); plate(s.line, s.ask ? [btn('Listen anyway', () => turn(true)), btn('No', () => plate(''))] : []); }
/* anything else that has the microphone comes first: the wake word waits for it */
setInterval(() => { if (!waker || !waker.on) return; const taken = !!rec || V.busy() || (window.JASK && window.JASK.open && window.JASK.open()) || !!(window.JLIVE_TALK && window.JLIVE_TALK.on); if (taken && !waker.held) { waker.pause(); waker.held = true; } else if (!taken && waker.held) { waker.held = false; waker.resume(); } }, 400);
try { if (localStorage.getItem('jarvis.wake') === 'word') wake().then((w) => w.back()); } catch (e) { /* off */ }
function around(t) {
  if (window.JPHONE && window.JPHONE.takes && window.JPHONE.takes(t)) return false;          // "play some Drake", "directions to the gym": his phone, not the house
  if (!window.JPHONE && /^(?:(?:ok(?:ay)?|hey|jarvis|start|run|begin|its|it is)[ ,]+)*(?:my )?[a-z]+ (?:mode|night|time|routine)[.!]?$/i.test(t.trim())) return false;
      const b = DO.bare(t), w = wants; wants = null;
  if (w && w.first && /^(?:it is made(?: run it)?|its made|made it|i made it|its there)$/.test(b)) { house.made(w.name); homeward({ text: `Asking your phone: ${w.name}.`, say: `${w.name}.`, run: w.then, name: w.name }); return true; }
  if (/^(?:(?:start |keep )?listen(?:ing)? for (?:hey jarvis|your name)|(?:turn on |switch on )?hey jarvis(?: on)?)$/.test(b) && b !== 'hey jarvis') { turn(false); return true; }
  if (/^(?:stop listening for (?:hey jarvis|your name)|(?:turn|switch) off hey jarvis|hey jarvis off)$/.test(b)) { if (waker) waker.off(); try { localStorage.removeItem('jarvis.wake'); } catch (e) { /* off */ } note('I stopped listening for my name.'); return true; }
  const h = house.hear(t); if (!h) return false; if (h.ask) { ask(h.ask); return true; }
  if (!APPLE && (h.run || h.first)) return false; if (!IOS && (h.run || h.first) && !/^(?:.* )?(?:Lights .*|Set Temperature|Movie Night|Bedtime|I Am .*)$/.test(h.name) && !house.own(t)) return false;      // on the Mac its own tools play music and set alarms
  homeward(h); return true;
}

/* ------------------------------------------------------------------ "slower", "pause", "say that again": about the talking itself. true = done here, nobody is asked */
const DICTATE = /^(?:(?:hey |ok(?:ay)? )?jarvis,? )?(?:please )?(?:let me dictate|dictate|take dictation|start dictat(?:ing|ion))(?: (?:of |for )?(?:an?|my|the) ([^.?!]{2,40}))?[.!]?$/i;
export function command(text) {
  const t = DO.fix(text, learned()), w = DICTATE.exec(t); if (w) { dictate(w[1]); return true; }
  if (rambles(t) && !(window.JLIVE_TALK && window.JLIVE_TALK.on)) { dictate('', true); return true; } if (heap && heap.hear(t)) return true;
  if (around(t)) return true; const c = voiceCommand(t), h = V.current(), v = V.settings(); if (!c) return false;
  const again = (line) => { if (h) { note(line || ''); return true; } if (!last) return false; note(line || ''); if (V.isOn()) say(last.text); return true; };
  if (c.do === 'deaf') { if (rec) field.value = ''; deaf(); note('The microphone is off.'); return true; }
  if (c.do === 'hush') { if (!h && !c.listen) return false; hush(); if (c.listen) listen(); return true; }
  if (c.do === 'name') { const line = V.teach(c.word, c.as); note(line); if (V.isOn()) V.say(line, { lights: true }); return true; }
  if (c.do === 'full') { offer(true); return true; }
  if (c.do === 'pause') return !!h && h.pause();
  if (c.do === 'goon') return !!h && h.paused() && h.resume();
  if (c.do === 'skip') return !!h && h.skip(c.by);
  if (c.do === 'repeat') { if (!last) return false; if (c.slow) V.set({ speed: v.speed - 0.12 }); hush(); if (V.isOn()) say(last.text); else note('My voice is off. Turn the speaker on and I say it again.'); return true; }
  if (c.do === 'speed') { const line = V.tune(c); if (!h && /brief/i.test(t) && window.JHOME) { window.JHOME.brief(); note(line); return true; } if (!again(line)) { note(line); } return true; }
  if (c.do === 'soft') { const line = V.tune(c); if (c.by) { note(V.isOn() ? line : line + ' My voice is off right now.'); if (!h) V.say(line, { lights: true }); return true; } if (!again()) note(line); return true; }
  if (c.do === 'voice') { const all = Object.keys(V.VOICES); V.set({ voice: c.to || all[(all.indexOf(v.voice) + 1) % all.length] }); note(''); if (V.isOn()) V.say('This is my voice now.', { lights: true }); return true; }
  pickDevice(c.do, c.to).then((line) => { note(line); if (c.do === 'out' && !h && last && V.isOn()) say(last.text); }); return true;
}
/** more.html hands over how a question is asked */
export function wire(o) { ask = o.ask; return window.JVOICE; }
window.JVOICE = { say, hush, isOn, unlock, note, listen, deaf, words, command, wire, get hearing() { return !!rec; } };
