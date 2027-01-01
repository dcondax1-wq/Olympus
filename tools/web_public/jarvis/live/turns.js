/* THE TALK WITHOUT GOOGLE'S LIVE VOICE: he talks, JARVIS answers, he listens again, until "that's all" or End. Used when there is no key, and by itself when Google refuses.
 *   createTurns(U) -> { start({ not }), stop(), tap(), on, phase }      start and tap belong inside a tap (an iPhone gives sound and microphone only then)
 *   U = { on(type, detail), turn(text) -> Promise<reply> (the page's own road: the answer stands on the screen), first(text) -> reply | null, keys() -> { groq, gemini } }
 *   U.on('clock', { ms }) = he is taken to be done in ms, 0 = not now     U.on('state', { state, you, sure, line })     state: off | opening | listening | hearing | thinking | speaking | paused | type          U.on('why', { why, text }) = it cannot go on, and the true reason
 * The ears are voice-mode.js (the phone's own dictation, or his own key where the phone has none), the voice is say.js: nothing JARVIS says leaves the device. Test: tests/test_n0101_talk_turns.cjs */
import { createConversation, answerStream, isIOS } from '../voice-mode1.js';
import { createTalker, createHearing, createLevels, createMic, wavOf, pickDevice } from '../voice-engines.js';
import { progress, isOn, busy } from '../say.js';
import * as E from './endings.js?v=1';
const IOS = isIOS(navigator.userAgent, navigator.maxTouchPoints), APP = navigator.standalone === true || (window.matchMedia && matchMedia('(display-mode: standalone)').matches);
/** one plain sentence each: what is true, and what helps */
export const WHY = {
  app: 'This phone refused dictation inside the installed app: use the microphone on your keyboard, or add the free Google key.',
  deaf: 'Your iPhone stopped passing me your words: a fault in iOS, not you. Use the microphone on your keyboard, it sends by itself.',
  dictation: 'Dictation is switched off on this phone: turn it on under Settings, General, Keyboard.',
  none: 'This browser cannot write down what you say: use the microphone on your keyboard, or add the free Google key.',
  mic: 'The microphone is blocked for this site: allow it in the settings of the phone or the browser, then tap again.',
  micbusy: 'I get no sound from the microphone: another app has it, or there is none here.',
  signal: 'The phone\'s dictation has no signal right now, so type to me.',
  off: 'My voice is switched off, so my answers are only on the screen.',
  silent: 'My voice did not come, so the answer is on the screen.',
};
/** what the phone's dictation said when it refused -> which of the sentences is true */
export function readEar(err, o = {}) {
  const ios = o.ios ?? IOS, app = o.app ?? APP; if (err === 'service-not-allowed') return ios ? (app ? 'app' : 'dictation') : 'none'; if (err === 'not-allowed') return 'mic'; if (err === 'audio-capture') return 'micbusy'; if (err === 'network') return 'signal'; if (err === 'language-not-supported') return 'none'; return '';
}
/** his voice is still on its way: say how far it is */
export const silent = () => { const p = progress(); return p.line ? `My voice is still loading (${Math.floor(p.part * 100)} percent), so the answer is on the screen.` : WHY.silent; };
export const STATE = { off: 'off', starting: 'opening', listening: 'listening', hearing: 'hearing', thinking: 'thinking', speaking: 'speaking', paused: 'paused', type: 'type' };
export const PLAIN = /^(?:Listening\. Just talk\.|I hear you\.|Thinking\.|Talk or tap to cut in\.|Tap to cut in\.|Getting the microphone\.|Paused\. Tap to go on\.|Tap to go on\.)$/;

const plain = (t) => String(t || '').toLowerCase().replace(/[^a-z0-9]+/g, '');
/** the words an AI is writing for THIS question stand on the page already: a piece of work on the side, which fires the same event, is not read out */
const stands = (t) => { const a = document.getElementById('ansa'); return !a || plain(a.textContent).includes(plain(t).slice(0, 40)); };

/* "HEY JARVIS" FOR A WHILE AFTER THE TALK. When a talk ended by itself because nobody spoke, an ear stays open for ten minutes, for his name only, and the page is told: 'jarvis:standby' { on: true, until, off() } or { on: false } or, once, { on: false, ask, line, allow(yes) }; jarvis-voice.js shows the sign for it.
 * It NEVER opens before his yes: a microphone that stays open is his choice. After the first talk that ends this way he is asked once, with the true sentence about where the sound goes (it stays on this computer where the browser
 * writes the words down by itself, 'processLocally'; else it goes to the browser's maker). Yes = on from then, No or no answer = never asked again; "keep an ear open" and "stop listening for your name" change it any time.
 * One switch: localStorage 'jarvis.wake.here' = 'on' | 'off' | 'asked'. On computers only, never while the page is hidden, never after "stop" or End. Nothing heard is kept, only what stands behind the name is used. */
const HERE_KEY = 'jarvis.wake.here', FOR = 600e3, get = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } }, MAKER = /\bEdg\//.test(navigator.userAgent) ? 'Microsoft' : 'Google';
export const EAR_ON = /^(?:(?:jarvis|ok|okay|please|yes) )*(?:keep an ear open(?: for me)?|(?:keep )?listen(?:ing)? for (?:hey jarvis|your name)|stay around)(?: (?:please|jarvis))*$/, EAR_OFF = /^(?:(?:jarvis|ok|okay|please) )*(?:(?:stop|dont|do not|no) (?:listen(?:ing)? for (?:hey jarvis|your name)|keep(?:ing)? an ear open))(?: (?:please|jarvis))*$/;
export function createStandby(onName) {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition; let r = null, until = 0, clock = 0, local = false, means = null, nr = 0, bad = 0, here = false; const tell = (d) => window.dispatchEvent(new CustomEvent('jarvis:standby', { detail: d }));
  const shut = () => { const x = r; r = null; if (x) { x.onresult = x.onend = x.onerror = null; try { x.abort(); } catch (e) { /* ended */ } } }, taken = () => isOn() && busy() || !!(window.JVOICE && window.JVOICE.hearing) || !!(window.JLIVE_TALK && window.JLIVE_TALK.on);
  const put = (v) => { try { localStorage.setItem(HERE_KEY, v); } catch (e) { /* this page only */ } };
  function allow(yes) { put(yes ? 'on' : 'off'); if (!yes) off(); return yes; }
  function off() { nr++; clearInterval(clock); shut(); until = 0; if (here) { here = false; tell({ on: false }); } }
  function hear() {
    if (r || !until || taken()) return; let t = 0, done = false; const x = r = new SR(); x.lang = 'en-US'; x.continuous = x.interimResults = true; if (local) x.processLocally = true;
    const fire = (rest) => { if (done || r !== x) return; done = true; clearTimeout(t); off(); onName(rest); };
    x.onresult = (e) => { if (r !== x || done) return; bad = 0; const l = e.results[e.results.length - 1], hit = means(l[0].transcript); if (!hit) return; clearTimeout(t); if (l.isFinal && (!hit.rest || E.ending(hit.rest) === 'done')) { fire(hit.rest); return; } t = setTimeout(() => fire(hit.rest), hit.rest ? E.patience(hit.rest, { done: 450, unsure: 1100, open: 2500 }) : 700); };
    x.onerror = (e) => { if (r === x && /not-allowed|audio-capture|language/.test((e && e.error) || '')) off(); }; x.onend = () => { if (r !== x) return; r = null; if (!done && ++bad > 200) off(); }; try { x.start(); } catch (e) { r = null; off(); }
  }
  async function start() {
    off(); if (IOS || !SR || document.hidden || get(HERE_KEY) === 'off' || get('jarvis.wake') === 'word') return false; const my = ++nr;          // "Hey JARVIS" all the time (jarvis-voice.js) is on already: one ear is enough
    try { local = !!SR.available && (await SR.available({ langs: ['en-US'], processLocally: true })) === 'available'; } catch (e) { local = false; }
    if (my !== nr) return false; if (get(HERE_KEY) !== 'on' && get('jarvis.wake.net') !== '1') { if (!get(HERE_KEY)) { put('asked'); tell({ on: false, ask: true, line: `After a talk I can listen for "Hey JARVIS" for ten minutes. ${local ? 'The sound stays on this computer.' : `This browser sends that sound to ${MAKER}.`}`, allow }); } return false; }          // asked once in his life, never again
    try { means = means || (await import('../anywhere-wake.js')).means; } catch (e) { return false; } if (my !== nr || document.hidden) return false;
    until = Date.now() + FOR; here = true; bad = 0; tell({ on: true, until, off }); hear(); clock = setInterval(() => { if (Date.now() > until) off(); else if (taken()) shut(); else hear(); }, 400); return true;
  }
  document.addEventListener('visibilitychange', () => { if (document.hidden) off(); }); window.addEventListener('pagehide', off);
  return { start, off, get on() { return here; }, allow };
}

/** A CALL BEGAN on this device (the calls' own ear answered J.ask: { intent: 'call_...', text: 'Calling ...', apps: [{ href, label }], private }): two words without a name, the button for it when there is one (U.act, the slim line
    of the screen), and the talk ends by itself with why 'handoff', because the call needs the microphone. A question about it ('call_ask') or "I could not" stays an ordinary answer. The same as onCall() in ask.js */
const RINGS = /^(?:calling|ringing|discord is opening|i pressed call)\b/i;
export function callOf(r, act) {
  if (!r || !r.text || !/^call/.test(r.intent || '') || r.pending || r.intent === 'call_ask') return r; const text = String(r.text).trim(), L = [].concat(r.links || [], r.apps || []).filter((l) => l && l.href), rings = RINGS.test(text); if (!rings && !L.length) return r;
  if (act) act({ text: text.slice(0, 120), state: L.length ? 'tap' : 'done', ...(L.length ? { href: L[0].href, label: String(L[0].label || 'Open').slice(0, 40) } : {}) }); if (!rings) return r;
  const two = /^discord/i.test(text) ? 'Opening Discord.' : /^ringing/i.test(text) ? 'Ringing now.' : 'Calling now.'; return { text: two, say: two, end: 'handoff' };
}
export function createTurns(U) {
  let C = null, called = null, last = '', not = {}, told = ''; const why = (k, text) => { if (told === k) return; told = k; U.on('why', { why: k, text: text || WHY[k] }); };
  const talker = createTalker(), speak = talker.speakStream;
  talker.speakStream = async (w, on) => { const r = await speak(w, on); if (r.why === 'off') why('off'); else if (r.why === 'silent') why('silent', silent()); return r; };          // no sound came: the real reason, not a shrug
  function change(d) {
    if (d.phase === 'off') { last = ''; U.on('state', { state: 'off', why: d.why }); if (d.why === 'quiet') setTimeout(() => { if (!C.active()) ear.start(); }, 400); return; }
    const k = readEar(last); if (d.phase === 'type' || (d.phase === 'paused' && (d.why === 'mic' || /^(?:app|dictation|none)$/.test(k)))) { const w = d.why === 'deaf' ? 'deaf' : k || (d.why === 'mic' && !window.SpeechRecognition && !window.webkitSpeechRecognition ? 'none' : /blocked/.test(d.line) ? 'mic' : 'signal'); C.end(); why(w); return; }
    U.on('state', { state: STATE[d.phase] || 'listening', you: d.you, sure: d.sure, line: PLAIN.test(d.line || '') ? '' : d.line || '' });
  }
  /** his question -> what JARVIS says, from the first whole sentence on ('jarvis:words', jarvis/chain.js), and the rest of it for "more". The question is on its way at once, whether anybody listens or not */
  function answer(t) {
    const low = t.toLowerCase().replace(/[’']/g, '').replace(/[^a-z ]+/g, ' ').replace(/\s+/g, ' ').trim(); if (EAR_ON.test(low) && !IOS) { ear.allow(true); return { text: 'When we stop, I listen ten more minutes, for my name only. Close the page and I hear nothing.' }; } if (EAR_OFF.test(low)) { ear.allow(false); return { text: 'Okay, then I only listen when you tap.' }; }
    const A = answerStream(), hear = (e) => { const d = e.detail; if (d && !d.who && typeof d.text === 'string' && stands(d.text)) A.words(d); }; window.addEventListener('jarvis:words', hear);
    (async () => (await U.first(t)) || (await U.turn(t)) || {})().then((r) => A.reply(callOf(r, U.act)), () => A.fail()).then(() => window.removeEventListener('jarvis:words', hear)); return A;
  }
  const make = () => createConversation({ talker, endings: E, pickDevice, wavOf, createLevels, createMic, onchange: change, onclock: (ms) => U.on('clock', { ms }), quietMs: IOS ? 40000 : 20000, answer,
    hearing: createHearing({ keys: () => { const k = U.keys() || {}; return { groq: k.groq, gemini: not.gemini ? '' : k.gemini }; } }) });
  const ear = createStandby((rest) => { called = { rest, at: Date.now() }; const L = window.JLIVE_TALK; if (L && L.start && !L.on) L.start(); else api.start(); });          // he said the name: the same way in as a tap, and his words behind the name are the first question
  const api = {
    /** not = { gemini: true }: the key was just refused, so his words are not sent there either */
    start(o = {}) { not = o.not || {}; last = told = ''; ear.off(); if (!C) C = make(); if (C.active()) return true; const by = called; called = null; const p = C.tap(); if (by && Date.now() - by.at < 5000) Promise.resolve(p).then((ok) => { if (ok !== false && C.active()) C.hears(by.rest || 'hey jarvis'); }); return p; },
    stop() { if (C && C.active()) C.end(); }, tap() { if (C) return C.tap(); return false; }, /** the big button: what he said until now is the question, whatever the room does */ send() { if (C) return C.send(); return false; }, /** the dictation refused (the page listens to every one of them) */ refused(k) { last = k; },
    get on() { return !!C && C.active(); }, get phase() { return C ? C.phase() : 'off'; }, voiceOn: isOn, /** the ear for his name after a talk: { on, start(), off(), allow(yes) } */ ear,
  };
  return api;
}
