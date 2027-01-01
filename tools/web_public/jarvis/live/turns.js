/* THE TALK WITHOUT GOOGLE'S LIVE VOICE: he talks, JARVIS answers, he listens again, until "that's all" or End. Used when there is no key, and by itself when Google refuses.
 *   createTurns(U) -> { start({ not }), stop(), tap(), on, phase }      start and tap belong inside a tap (an iPhone gives sound and microphone only then)
 *   U = { on(type, detail), turn(text) -> Promise<reply> (the page's own road: the answer stands on the screen), first(text) -> reply | null, keys() -> { groq, gemini } }
 *   U.on('state', { state, you, sure, line })     state: off | opening | listening | hearing | thinking | speaking | paused | type          U.on('why', { why, text }) = it cannot go on, and the true reason
 * The ears are voice-mode.js (the phone's own dictation, or his own key where the phone has none), the voice is say.js: nothing JARVIS says leaves the device. Test: tests/test_n0101_talk_turns.cjs */
import { createConversation, createVad, isIOS } from '../voice-mode.js';
import { createTalker, createHearing, createLevels, createMic, wavOf, pickDevice } from '../voice-engines.js';
import { progress, isOn } from '../say.js';
const IOS = isIOS(navigator.userAgent, navigator.maxTouchPoints), APP = navigator.standalone === true || (window.matchMedia && matchMedia('(display-mode: standalone)').matches);
/** one plain sentence each: what is true, and what helps */
export const WHY = {
  app: 'This phone refused dictation inside the installed app: use the microphone on your keyboard, or add the free Google key.',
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

/** "Send" resets the ear and only then asks how long he talked (voice-mode.js, tap): without this his words would be thrown away */
export function patient(v) { let kept = 0; return { ...v, reset() { kept = v.talked(); v.reset(); queueMicrotask(() => { kept = 0; }); }, talked: () => v.talked() || kept }; }

export function createTurns(U) {
  let C = null, last = '', not = {}, told = ''; const why = (k, text) => { if (told === k) return; told = k; U.on('why', { why: k, text: text || WHY[k] }); };
  const talker = createTalker(), speak = talker.speakStream;
  talker.speakStream = async (w, on) => { const r = await speak(w, on); if (r.why === 'off') why('off'); else if (r.why === 'silent') why('silent', silent()); return r; };          // no sound came: the real reason, not a shrug
  function change(d) {
    if (d.phase === 'off') { last = ''; U.on('state', { state: 'off', why: d.why }); return; }
    const k = readEar(last); if (d.phase === 'type' || (d.phase === 'paused' && (d.why === 'mic' || /^(?:app|dictation|none)$/.test(k)))) { const w = k || (d.why === 'mic' && !window.SpeechRecognition && !window.webkitSpeechRecognition ? 'none' : /blocked/.test(d.line) ? 'mic' : 'signal'); C.end(); why(w); return; }
    U.on('state', { state: STATE[d.phase] || 'listening', you: d.you, sure: d.sure, line: PLAIN.test(d.line || '') ? '' : d.line || '' });
  }
  const make = () => createConversation({ talker, vad: patient(createVad()), pickDevice, wavOf, createLevels, createMic, onchange: change, quietMs: IOS ? 40000 : 20000, byeLine: 'Okay. Tap me any time.',
    hearing: createHearing({ keys: () => { const k = U.keys() || {}; return { groq: k.groq, gemini: not.gemini ? '' : k.gemini }; } }),
    answer: async (t) => { const r = (await U.first(t)) || (await U.turn(t)) || {}; return { text: r.quiet ? 'It is on your screen.' : r.say || r.text || 'It is on your screen.', private: !!r.private, end: !!r.end || r.control === 'stop' }; } });
  return {
    /** not = { gemini: true }: the key was just refused, so his words are not sent there either */
    start(o = {}) { not = o.not || {}; last = told = ''; if (!C) C = make(); if (C.active()) return true; return C.tap(); },
    stop() { if (C && C.active()) C.end(); }, tap() { if (C) return C.tap(); return false; }, /** the dictation refused (the page listens to every one of them) */ refused(k) { last = k; },
    get on() { return !!C && C.active(); }, get phase() { return C ? C.phase() : 'off'; }, voiceOn: isOn,
  };
}
