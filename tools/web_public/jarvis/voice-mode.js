// A conversation with JARVIS, without a look of its own (2026-12-25; his voice is say.js since 2026-12-30): jarvis-ask.js ("Keep talking") draws it.
//   import { createConversation } from './voice-mode.js';
//   import { createTalker, createHearing, createLevels, createMic, wavOf } from './voice-engines.js';
//   const talk = createConversation({ talker: createTalker(), hearing: createHearing({ keys: () => ({ groq, gemini }) }), wavOf, createLevels, createMic,
//     answer: (text, { signal }) => J.ask(text) });          // a string, a reply { say | text, private, end }, or any iterator of words
//   button.onclick = () => talk.tap();        // ONE button, always inside the tap: starts, cuts in, sends now, or goes on after a call
//   talk.end() · talk.submit('typed words') · talk.phase() · talk.active() · talk.stats()
// Events on window:
//   'jarvis:talk'   { phase, line, you, said, why }   phase: off | starting (the microphone question may be up) | listening | hearing | thinking | speaking | paused | type
//                   line = plain words for the screen; you = what he said (sure = the part of it that is certain); said = the sentence being spoken; why = quiet | bye | end | call | hidden | tap | mic
//   'jarvis:level'  { in, out, est }                  0..1, once a frame while it is on. est = one of them is a guess, not sound (the phone's own dictation gives no loudness)
// How it hears: with a Groq or Gemini key the page records and that company writes the words down (works in Safari and in the installed app, he can cut
// in by talking); the first time, line says which company. No key: the phone's own dictation, where the phone has one (on an iPhone cutting in is
// then by tap only: iOS gives the microphone to one of them). Neither: phase 'type'.
// iPhone rules kept here: everything starts inside a tap; ONE audio session ('play-and-record': speaker, not earpiece, and the ring switch does not mute it),
// given back at the end; a phone call, Siri or another app = everything stops and lets go of the mic, and the next tap goes on. opts.loud: the mic is closed
// while he speaks ('playback', full volume; then cutting in is by tap), for an iPhone that plays him too quietly.
import { settings, fullVoice, set as setVoice, allSentences, tune, teach, VOICES } from './say.js';
export const isIOS = (ua, touchPts) => /iPad|iPhone|iPod/.test(String(ua || '')) || (/Macintosh/.test(String(ua || '')) && (touchPts || 0) > 1);
const safe = (f, d) => { try { return f(); } catch (_) { return d; } };
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
export const TOLD_KEY = 'jarvis.talk.told';
const bare = (t) => String(t || '').toLowerCase().replace(/[’']/g, '').replace(/[^a-z0-9 ]+/g, ' ').replace(/\b(jarvis|please|hey|ok|okay|alright|well|um|uh)\b/g, ' ').replace(/\s+/g, ' ').trim();
export const isBye = (t) => /^((no )?(thanks|thank you|cool|great|good|nope|no|yeah|yes) )?(thats (all|it|everything)|that is (all|it|everything)|that will be all|thatll be all|im (done|good|all set)|we(re| are) done|good ?bye|bye( bye)?|good ?night|see (you|ya)( later)?|stop (listening|talking)|end( (the )?(call|conversation|chat))?|voice mode off|exit voice mode|nothing else)( (for (now|today)|thanks|thank you|bye|good ?night))*$/.test(bare(t));
export const isHush = (t) => /^(stop|wait|hold on|hang on|quiet|be quiet|shush|shut up|enough|one (second|sec|moment)|never ?mind|cancel)( (stop|wait|it|that))*$/.test(bare(t));
/** what he may say about the talking itself, any time: "go on", "say that again", "slower", "whisper", "normal voice", "use Reuben's voice". '' = a question */
export function voiceCommand(text) {
  const t = bare(text).replace(/\b(can you|could you|would you|now|for me)\b/g, ' ').replace(/\s+/g, ' ').trim(); let m;
  // how a name is said. "say X like Y" is not taken: that is a sentence for somebody else
  const raw = String(text || '').trim().replace(/^(?:(?:hey |ok(?:ay)? )?jarvis,? )?(?:please )?/i, '').replace(/[.!]+$/, ''), WHO = '["“]?([\\p{L}][\\p{L}\\p{N}\'’ -]{0,38}?)["”]?', HOW = '["“]?([\\p{L}][\\p{L}\\p{N}\'’ -]{0,58}?)["”]?';
  if ((m = new RegExp(`^(?:pronounce ${WHO} (?:as|like)|${WHO} is pronounced(?: as| like)?) ${HOW}$`, 'iu').exec(raw)) && !/^(?:how|what|who|it|that|this)\b/i.test(m[1] || m[2]) && !/\b(?:wrong|badly|right|correctly|the same)$/i.test(m[3])) return { do: 'name', word: m[1] || m[2], as: m[3] };
  if ((m = new RegExp(`^forget how (?:to|i) (?:say|pronounce) ${WHO}$`, 'iu').exec(raw))) return { do: 'name', word: m[1], as: '' };
  if (/^(go on|continue|keep going|carry on|resume|finish( that| it)?|keep talking)$/.test(t)) return { do: 'goon' };
  if ((m = /^(?:say (?:that|it) (?:again|once more)|repeat(?: that| it)?|come again|pardon(?: me)?|(?:what did you (?:just )?say|what was that)(?: again)?|(?:say|repeat|read) (?:that|it|your last answer|the last answer|the answer|what you (?:just )?said)(?: (?:again|once more|(?:one|once) more time|back))?(?: to me)?|i (?:didnt|did not) (?:catch|hear|get) (?:that|it|you)|(?:one|once) more(?: time)?|again)(?: (slower|slowly|more slowly))?$/.exec(t))) return { do: 'repeat', slow: !!m[1] };
  const READ = '(?:(?:speak|talk|go|read(?: (?:it|that|this|(?:me )?(?:the|my) \\w+))?) )?(?:a (?:bit|little) )?';
  if (new RegExp('^' + READ + '(slower|more slowly|slow down)( a (bit|little))?$|^(you re|youre|thats|you are) too fast$').test(t)) return { do: 'speed', by: -0.12 };
  if (new RegExp('^' + READ + '(faster|quicker|more quickly|speed up)( a (bit|little))?$|^(you re|youre|thats|you are) too slow$').test(t)) return { do: 'speed', by: 0.12 };
  const BIT = '(?: (?:a (?:bit|little)|please|more))*', SAY = '(?:(?:speak|talk|be|make it|a (?:bit|little)|even|still|much) )*';
  if (new RegExp(`^${SAY}louder${BIT}$|^(?:speak|talk) up${BIT}$|^(?:turn )?(?:the |your )?(?:volume|voice) up$|^turn up (?:the |your )?(?:volume|voice)$|^(?:raise|increase) (?:the |your )?(?:volume|voice)$|^(?:you re|youre|you are|thats) too (?:quiet|soft|low)$|^i (?:cant|cannot|can barely|can hardly) hear you$`).test(t)) return { do: 'soft', on: false, by: 1 };
  if (new RegExp(`^${SAY}(?:quieter|softer)${BIT}$|^(?:turn )?(?:the |your )?(?:volume|voice) down$|^turn down (?:the |your )?(?:volume|voice)$|^(?:lower|decrease) (?:the |your )?(?:volume|voice)$|^(?:you re|youre|you are|thats) too loud$|^not so loud$`).test(t)) return { do: 'soft', on: true, by: -1 };
  if (/^(whisper|(start )?whispering|(speak|talk) (quietly|softly|in a whisper)|keep it down|whisper mode( on)?)$/.test(t)) return { do: 'soft', on: true };
  if (/^(stop whispering|(use )?(your )?normal voice|(speak|talk) normally|whisper mode off|no whisper(ing)?)$/.test(t)) return { do: 'soft', on: false };
  if ((m = /^(?:(?:use|switch to|change to|be|give me|i want|(?:speak|talk) (?:as|like)|change (?:your|the) voice to) )(\w+?)s?( voice)?$/.exec(t)) && VOICES[m[1]]) return { do: 'voice', to: m[1] };
  if (/^((change|switch)( (your|the))? voice|(use )?(a )?(different|another|next) voice)$/.test(t)) return { do: 'voice', to: '' };
  if (/^(pause( (it|that|the (reading|briefing)))?|hold that)$/.test(t)) return { do: 'pause' };
  if (/^(skip( (it|that|this|this (one|part|sentence)|ahead))?|next( (one|part|sentence))?)$/.test(t)) return { do: 'skip', by: 1 };
  if (/^(go back|back( a (bit|sentence))?|previous( (one|part|sentence))?)$/.test(t)) return { do: 'skip', by: -1 };
  if (/^(yes )?(get|download|fetch|load) (your|the) (full|best|better|big) voice$/.test(t)) return { do: 'full' };
  if (/^stop (reading|talking|it|that)( (out loud|aloud))?$/.test(t)) return { do: 'hush' };
  if (/^stop (reading|talking)( (out loud|aloud))? and (answer (my|this|a|another) (new )?question|listen( to me)?)$/.test(t)) return { do: 'hush', listen: true };
  if (/^(stop listening|(turn|switch) (the |your )?(mic|microphone) off|(turn|switch) off (the |your )?(mic|microphone)|mute (the |your |my )?(mic|microphone))$/.test(t)) return { do: 'deaf' };
  if ((m = /^(?:use|switch to|listen (?:with|through|on)) (?:my |the )?(headset|headphones|earbuds|airpods|phone|computer|laptop|built ?in)( (?:mic|microphone))?(?: (?:mic|microphone))?(?: for (?:this|the) (?:conversation|talk|call))?$/.exec(t))) return { do: 'mic', to: m[1] };
  if ((m = /^(?:read|play|say) (?:this|it|that|the \w+) (?:through|on|with|over) (?:my |the )?(headset|headphones|earbuds|airpods|speakers?|phone|computer|laptop)$/.exec(t))) return { do: 'out', to: m[1] };
  return '';
}
/** the same for any other road (a typed line, an answer engine): "louder" -> done, and the line that says so. '' = not about that */
export function tuneBy(text) { const c = voiceCommand(text); return !c ? '' : c.do === 'name' ? teach(c.word, c.as) : c.do === 'speed' || c.do === 'soft' ? tune(c) : ''; }
/** his own voice coming back through the mic: nearly all the words heard are words just spoken */
export function isEcho(heard, spoken) {
  const h = bare(heard).split(' ').filter(Boolean), s = ' ' + bare(spoken) + ' ';
  if (!h.length) return true;
  if (h.length < 3) return false;                                      // "stop", "yes": his, always
  let hit = 0; for (let i = 0; i + 1 < h.length; i++) if (s.indexOf(' ' + h[i] + ' ' + h[i + 1] + ' ') >= 0) hit++;
  return hit / (h.length - 1) >= 0.7;
}
/** when he starts and stops talking, from the mic's own sound. feed(rms, ms, outRms) -> '' | 'start' | 'end'. While JARVIS speaks (outRms > 0) his voice in
    the mic is expected: only something clearly louder, for longer, counts */
export function createVad(opts) {
  const o = Object.assign({ min: 0.008, up: 3, onMs: 120, bargeMs: 260, offMs: 850, maxMs: 30000 }, opts || {});
  let floor = 0.003, on = false, run = 0, quiet = 0, len = 0, couple = 0.25;
  return {
    feed(rms, ms, out) {
      const thr = Math.min(0.06, Math.max(o.min, floor * o.up)), need = out > 0 ? Math.max(thr * 1.4, couple * out * 2.2) : on ? thr * 0.7 : thr, hot = rms > need;
      if (!on) {
        if (!hot) { floor += (rms - floor) * (rms < floor ? 0.2 : 0.02); if (out > 0.01) couple += (Math.min(1, rms / out) - couple) * 0.05; run = Math.max(0, run - ms * 2); return ''; }
        run += ms;
        if (run < (out > 0 ? o.bargeMs : o.onMs)) return '';
        on = true; quiet = 0; len = run; run = 0; return 'start';
      }
      len += ms; quiet = hot ? 0 : quiet + ms;
      if (quiet < o.offMs && len < o.maxMs) return '';
      on = false; run = 0; return 'end';
    },
    talked: () => Math.max(0, len - quiet), on: () => on, reset() { on = false; run = 0; quiet = 0; len = 0; }, falseAlarm() { couple = Math.min(1.5, couple * 1.8); }, coupling: () => couple,
  };
}
const COMPANY = { groq: 'Groq', gemini: 'Google (Gemini)' };
export function createConversation(deps) {
  const d = deps && typeof deps === 'object' ? deps : {}, win = d.win || (typeof window !== 'undefined' ? window : {}), doc = d.doc || win.document || null, nav = d.nav || win.navigator || {};
  const talker = d.talker, hearing = d.hearing || null, mic = d.mic || d.createMic({ mediaDevices: nav.mediaDevices }), vad = d.vad || createVad(d.vadOpts);
  const SR = d.SpeechRecognition !== undefined ? d.SpeechRecognition : win.SpeechRecognition || win.webkitSpeechRecognition || null;
  const ios = d.ios !== undefined ? !!d.ios : isIOS(nav.userAgent, nav.maxTouchPoints), quietMs = d.quietMs || 12000, store = d.storage !== undefined ? d.storage : safe(() => win.localStorage, null);
  const Q = { phase: 'off', ear: '', you: '', sure: '', said: '' };
  let turn = 0, sess = 0, ctl = null, spoke = '', carry = '', ring = [], rec = [], recMs = 0, rate = 48000, took = false, rms = 0, evIn = 0, quietT = 0, sr = null, srHeard = false, barge = false, busyEar = 0, srBad = 0, waitT = 0, note = '';
  const levels = d.createLevels ? d.createLevels({ target: win, in: () => (Q.ear === 'own' || mic.live() ? inLevel(rms) : Q.phase === 'hearing' ? 0.35 + 0.35 * Math.exp(-(Date.now() - evIn) / 250) : 0), out: () => talker.level(), est: () => talker.est() || (!mic.live() && Q.phase === 'hearing') }) : null;
  const inLevel = (v) => (v > 0 ? clamp((20 * Math.log10(v) + 52) / 40, 0, 1) : 0);
  const LINE = { off: '', starting: 'Getting the microphone.', listening: 'Listening. Just talk.', hearing: 'I hear you.', thinking: 'Thinking.', speaking: '', paused: 'Tap to go on.', type: 'Type to me, and I will answer out loud.' };
  function set(phase, x) {
    const a = x || {}; Q.phase = phase;
    const line = [note, a.line !== undefined ? a.line : phase === 'speaking' ? (canCut() ? 'Talk or tap to cut in.' : 'Tap to cut in.') : LINE[phase]].filter(Boolean).join(' '); note = '';
    const det = { phase, line, you: Q.you, sure: phase === 'hearing' ? Q.sure : Q.you, said: Q.said, why: a.why || '' };
    safe(() => win.dispatchEvent(new CustomEvent('jarvis:talk', { detail: det }))); if (typeof d.onchange === 'function') safe(() => d.onchange(det));
  }
  const canCut = () => mic.live() && d.bargeIn !== false && !d.loud;
  const session = (t) => safe(() => { if (nav.audioSession) nav.audioSession.type = t; });
  const tellWho = (id) => { const k = safe(() => JSON.parse(store.getItem(TOLD_KEY) || '{}'), {}) || {}; if (k[id] || !COMPANY[id]) return; k[id] = 1; safe(() => store.setItem(TOLD_KEY, JSON.stringify(k))); note = `What you say goes to ${COMPANY[id]} to be written down, with your own key.${id === 'gemini' ? ' On a free key Google may use them to improve its products.' : ''}`; if (Q.phase === 'thinking' || Q.phase === 'hearing') set(Q.phase); };
  const armQuiet = () => { clearTimeout(quietT); quietT = setTimeout(() => { if (Q.phase === 'listening') end('quiet'); }, quietMs); };

  // ---------------------------------------------------------------- on / off
  /** inside a tap. -> Promise<bool> */
  async function start() {
    if (!talker) return false;
    const my = ++sess; ++turn; Q.you = Q.said = ''; carry = ''; barge = false; srBad = 0; vad.reset(); drop();
    Q.ear = hearing && hearing.ready() && nav.mediaDevices && !d.noMic ? 'own' : SR ? 'phone' : '';
    session(Q.ear ? 'play-and-record' : 'playback');
    talker.unlock();                                                  // before any await: still inside the tap
    const c = talker.context(); if (c) c.onstatechange = () => { if (my === sess && c.state === 'interrupted') lost('call'); };
    if (doc) doc.addEventListener('visibilitychange', hide);
    if (win.addEventListener) win.addEventListener('pagehide', hide);
    if (levels) levels.start();
    if (Q.ear === 'own') tellWho(hearing.who());
    if (Q.ear === 'own') set('starting');
    const needMic = Q.ear === 'own' || (Q.ear === 'phone' && !ios && !d.noMic);
    if (Q.ear === 'phone') listen();                                  // the phone's dictation must start in the tap itself
    if (needMic) {
      try { if (!(await openMic()) || my !== sess) return false; } catch (e) {
        if (my !== sess) return false;
        if (Q.ear === 'own') { if (e && /NotAllowed|Security/.test(e.name || '')) { release(); Q.ear = ''; set('type', { why: 'mic', line: 'The microphone is blocked. Allow it for this site in Settings, or type to me.' }); return false; } Q.ear = SR ? 'phone' : ''; listen(); }
      }
    } else if (!Q.ear) { listen(); return false; }
    if (Q.ear === 'own') listen();
    return true;
  }
  const openMic = () => mic.open(talker.context(), { sound, lost: () => lost('call') });
  function release() { stopRec(); clearTimeout(quietT); clearTimeout(waitT); mic.close(); vad.reset(); drop(); rms = 0; if (doc) doc.removeEventListener('visibilitychange', hide); if (win.removeEventListener) win.removeEventListener('pagehide', hide); const c = talker.context(); if (c) c.onstatechange = null; if (levels) levels.stop(); session('auto'); }
  function halt() { ++turn; if (ctl) safe(() => ctl.abort()); ctl = null; talker.stop(); took = barge = false; }
  function end(why) { if (Q.phase === 'off') return; ++sess; halt(); release(); Q.ear = ''; set('off', { why: why || 'end', line: why === 'quiet' ? 'I stopped listening. Tap when you need me.' : '' }); }
  function lost(why) { if (Q.phase === 'off' || Q.phase === 'paused') return; ++sess; halt(); release(); set('paused', { why, line: why === 'call' ? 'Something else took the sound. Tap to go on.' : 'Paused. Tap to go on.' }); }
  const hide = (e) => { if ((e && e.type === 'pagehide') || (doc && doc.visibilityState === 'hidden')) lost('hidden'); };

  // ---------------------------------------------------------------- his turn
  const drop = () => { ring = []; rec = []; recMs = 0; };
  function listen() {
    if (!Q.ear) { set('type', { why: 'mic' }); return; }
    took = barge = false; carry = ''; if (Q.ear === 'phone') srHeard = false;
    set('listening'); armQuiet();
    if (Q.ear === 'phone') startRec();
  }
  // every ~20 ms of microphone sound
  function sound(pcm, r) {
    rate = r; let s = 0; for (let i = 0; i < pcm.length; i++) s += pcm[i] * pcm[i]; rms = Math.sqrt(s / pcm.length);
    const p = Q.phase, ms = (pcm.length / r) * 1000, talking = p === 'speaking' && !barge;
    if (p === 'off' || p === 'starting' || p === 'paused' || p === 'type') return;
    if (Q.ear === 'phone') { if (talking && canCut() && vad.feed(rms, ms, talker.est() ? 0.1 : talker.rms()) === 'start') { vad.reset(); cutIn(); srHeard = false; startRec(); armBack(); } return; }
    if (talking && d.bargeIn === false) return;
    const ev = vad.feed(rms, ms, talking ? (talker.est() ? 0.1 : talker.rms()) : 0);
    if (vad.on() || ev === 'end') { rec.push(pcm); recMs += ms; } else { ring.push(pcm); while (ring.length * ms > 500) ring.shift(); }
    if (ev === 'start') {
      rec = ring.concat(rec); ring = []; clearTimeout(quietT);                    // the half second before he was noticed: his first word is whole
      if (talking) cutIn();
      else if (p === 'thinking') { if (ctl) safe(() => ctl.abort()); ctl = null; ++turn; talker.stop(); took = true; }      // he was not finished: the two halves are one question
      set('hearing');
    } else if (ev === 'end') heardAll();
  }
  function cutIn() { barge = true; talker.pause(); set('hearing'); }
  const armBack = () => { clearTimeout(waitT); waitT = setTimeout(() => { if (barge && !srHeard) { stopRec(); goOn(); } }, 4000); };
  function goOn() { barge = false; vad.falseAlarm(); if (talker.resume()) set('speaking'); else listen(); }             // a cough, or his own echo: the answer goes on where it was
  async function heardAll() {
    const pieces = rec, ms = vad.talked(), my = ++busyEar, s0 = sess; rec = []; recMs = 0;
    if (!pieces.length) return;
    const back = () => { if (barge) goOn(); else if (took && carry) { const c = carry; took = false; carry = ''; think(c); } else listen(); };
    if (ms < 180) { back(); return; }
    if (!barge) set('thinking');
    const was = turn;                                                 // not a new turn yet: a false alarm must let the running answer finish as itself
    let r = null;
    try { r = await hearing.hear(d.wavOf(pieces, rate), { ms, onwho: tellWho }); } catch (_) { r = null; }
    if (s0 !== sess || my !== busyEar || was !== turn) { if (r && r.text && s0 === sess && took) carry = (carry + ' ' + r.text).trim(); return; }
    if (!r) {                                                         // no company could write it down
      if (barge) { talker.stop(); barge = false; }
      if (SR) { Q.ear = 'phone'; if (ios) mic.close(); note = 'I am using the phone\'s own dictation now. Say that again.'; listen(); } else set('type', { line: 'I cannot hear you right now (the free limit or no signal). Type to me.' });
      return;
    }
    if (!r.text || (barge && isEcho(r.text, spoke))) { back(); return; }
    heard(r.text);
  }
  function heard(text) {
    const cut = barge; barge = false; clearTimeout(quietT); clearTimeout(waitT);
    if (cut || talker.busy()) talker.stop();
    if (isBye(text) || (!cut && !took && /^stop$/.test(bare(text)))) { Q.you = text; bye(); return; }
    if (isHush(text)) { ++turn; if (ctl) safe(() => ctl.abort()); ctl = null; Q.you = text; listen(); return; }
    if (!took && command(text)) return;
    const t = took && carry ? carry + ' ' + text : text; took = false; carry = '';
    think(t);
  }
  // about the talking itself: done here at once, no question asked. true = it was one
  let lastSaid = null;
  function command(text) {
    const c = voiceCommand(text), rest = talker.rest(), v = settings(); if (!c) return false;
    if (c.do === 'hush' || c.do === 'pause') { ++turn; if (ctl) safe(() => ctl.abort()); ctl = null; Q.you = text; listen(); return true; }        // quiet, and he listens. "go on" picks it up again
    if (c.do === 'skip') { if (!rest) return false; const l = allSentences(rest.text); if (c.by > 0) l.shift(); think(text, { text: l.join(' ') || 'That was all of it.', private: rest.private }); return true; }
    if ((c.do === 'mic' || c.do === 'out') && d.pickDevice) { think(text, d.pickDevice(c.do, c.to).then(async (line) => { if (c.do === 'mic' && mic.live()) { mic.close(); await openMic(); } return { text: line }; })); return true; }
    if (c.do === 'goon') { if (!rest) return false; think(text, rest); return true; }
    if (c.do === 'full') { fullVoice(true); think(text, { text: 'I am getting it. Stay on Wi-Fi until it is here.' }); return true; }
    if (c.do === 'name') { think(text, { text: teach(c.word, c.as) }); return true; }
    const slower = (by) => setVoice({ speed: Math.round((v.speed + by) * 100) / 100 });
    if (c.do === 'repeat') { if (!lastSaid) { think(text, { text: "I haven't said anything yet." }); return true; } if (c.slow) slower(-0.12); think(text, lastSaid); return true; }
    const then = (line) => think(text, rest ? { text: line + ' ' + rest.text, private: rest.private } : { text: line });       // cut in mid-answer: he goes on with it in the new way
    if (c.do === 'speed' || c.do === 'soft') { then(tune(c)); return true; }
    const all = Object.keys(VOICES); setVoice({ voice: c.to || all[(all.indexOf(v.voice) + 1) % all.length] }); then('This is my voice now.'); return true;
  }
  async function bye() {
    const my = ++turn, s0 = sess; if (ctl) safe(() => ctl.abort()); ctl = null; Q.said = d.byeLine || 'Okay. Tap me any time.'; set('speaking', { line: '' });
    await Promise.race([talker.speakStream(Q.said, {}), new Promise((ok) => setTimeout(ok, 6000))]);
    if (my === turn && s0 === sess) end('bye');
  }

  // ---------------------------------------------------------------- the phone's own dictation (no key)
  function stopRec() { const r = sr; sr = null; if (r) safe(() => (r.abort ? r.abort() : r.stop())); }
  function startRec() {
    stopRec();
    let sent = false, best = '';
    const r = safe(() => new SR(), null); if (!r) { Q.ear = ''; set('type', { why: 'mic' }); return; }
    sr = r; r.lang = 'en-US'; r.interimResults = true; r.continuous = false; r.maxAlternatives = 1;
    const go = (t) => { if (sent || sr !== r) return; sent = true; sr = null; safe(() => r.stop()); srBad = 0; if (barge && isEcho(t, spoke)) goOn(); else heard(t); };
    r.onresult = (e) => {
      if (sr !== r || sent) return;
      let fin = '', mid = ''; const l = (e && e.results) || [];
      for (let i = 0; i < l.length; i++) { const x = l[i] && l[i][0]; if (x) { if (l[i].isFinal) fin += x.transcript + ' '; else mid += x.transcript + ' '; } }
      best = (fin + mid).trim(); evIn = Date.now(); if (!best) return;
      srHeard = true; clearTimeout(quietT); Q.you = best; Q.sure = fin.trim(); set('hearing');
      if (fin.trim() && !mid.trim()) go(fin.trim());
    };
    const over = (err) => {
      if (sr !== r || sent) return;
      if (best) { go(best); return; }
      sr = null;
      if (err === 'not-allowed' || err === 'service-not-allowed') { if (srBad++ || !ios) { lost('mic'); return; } lost('tap'); return; }      // iOS wants a tap for this turn
      if (err === 'network' || err === 'audio-capture') { release(); Q.ear = ''; set('type', { why: 'mic', line: 'The phone\'s dictation is not working right now. Type to me.' }); return; }
      if (barge) { goOn(); return; }
      if (Q.phase === 'listening' || Q.phase === 'hearing') { const my = turn, s0 = sess; setTimeout(() => { if (s0 === sess && my === turn && !sr && Q.phase === 'listening') startRec(); }, 300); }
    };
    r.onerror = (e) => over((e && e.error) || 'error'); r.onend = () => over('');
    try { r.start(); } catch (_) { over('not-allowed'); }
  }

  // ---------------------------------------------------------------- his answer
  async function* wordsOf(x) {                                          // a string, a reply, an iterator, or a promise of one
    const v = await x;
    if (v && v[Symbol.asyncIterator]) { yield* v; return; }
    if (v && typeof v !== 'string' && v[Symbol.iterator]) { for (const y of v) yield typeof y === 'string' ? y + '\n' : { ...y, text: ((y && y.text) || '') + '\n' }; return; }      // finished lines
    if (typeof v === 'string') { yield v; return; }
    const t = v && (v.say || v.speak || v.text); if (v && v.end) endAfter = turn;
    yield { text: String(t || 'Sorry, something went wrong there. Ask me again.'), private: !!(v && v.private) };
  }
  let endAfter = -1;
  // his question; `own` = words he already has (go on, say that again): no brain is asked
  async function think(text, own) {
    const my = ++turn, s0 = sess; stopRec(); clearTimeout(quietT); if (ctl) safe(() => ctl.abort());
    ctl = new AbortController(); carry = text; Q.you = text; Q.said = ''; spoke = '';
    set('thinking');
    const src = own ? wordsOf(own.then ? own : { text: own.text, private: own.private }) : wordsOf(Promise.resolve().then(() => d.answer(text, { signal: my === turn && ctl ? ctl.signal : undefined })));
    const full = { text: '', private: false };
    const words = (async function* () { for await (const x of src) { const t = typeof x === 'string' ? x : x && x.text; full.text += t || ''; if (x && x.private) full.private = true; yield x; } })();
    if (!own) lastSaid = full;
    const quietMic = !!d.loud && mic.live();
    const r = await talker.speakStream(words, { onstart: () => { if (my !== turn) return; carry = ''; if (quietMic) { mic.close(); session('playback'); } },
      onsentence: (s) => { if (my !== turn) return; spoke += ' ' + s; Q.said = s; if (!barge) set('speaking'); } });
    if (my !== turn || s0 !== sess) return;
    ctl = null;
    if (barge) return;                                                 // he is talking right now: his words decide
    if (r.why === 'blocked') { lost('tap'); return; }
    if (!r.said.length) { Q.said = full.text.trim(); note = Q.said ? 'My voice did not come. The answer is on the screen.' : 'I could not say that one. Ask me again.'; }
    if (endAfter === my) { end('end'); return; }
    if (quietMic) { session('play-and-record'); try { await openMic(); } catch (_) { if (my === turn) lost('mic'); return; } if (my !== turn) return; }
    listen();
  }
  /** the one button, inside the tap */
  function tap() {
    const p = Q.phase;
    if (p === 'off' || p === 'paused') return start();
    if (p === 'type') { talker.unlock(); return start(); }
    if (p === 'speaking' || p === 'thinking') { halt(); vad.reset(); drop(); talker.unlock(); if (d.loud && Q.ear === 'own' && !mic.live()) { session('play-and-record'); openMic().then(listen, () => lost('mic')); } else listen(); return true; }
    if (p === 'hearing') { if (Q.ear === 'own') { heardAll(); vad.reset(); } else if (sr) safe(() => sr.stop()); return true; }           // "send it now"
    end('tap'); return true;                                           // starting or listening: a tap ends it
  }
  function submit(text) { const t = String(text || '').trim(); if (!t) return; if (Q.phase === 'off' || Q.phase === 'type') talker.unlock(); halt(); stopRec(); drop(); vad.reset(); think(t); }
  return { start, tap, end: () => end('end'), submit, phase: () => Q.phase, active: () => Q.phase !== 'off', sound,
    stats: () => ({ phase: Q.phase, ear: Q.ear, mic: mic.live(), you: Q.you, said: Q.said, voice: talker ? talker.voice() : '', coupling: +vad.coupling().toFixed(3) }) };
}
export default createConversation;
