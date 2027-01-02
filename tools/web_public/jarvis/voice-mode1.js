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
import { EAR } from './ear-state.js?v=1';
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
// ---------------------------------------------------------------- the small words of a talk (2027-01-01): said at once, and never the same one twice in a row
export const SMALL_KEY = 'jarvis.talk.small'; let smallNow = null;
const smallWas = () => smallNow || (smallNow = safe(() => JSON.parse(localStorage.getItem(SMALL_KEY)), null) || []).filter((x) => typeof x === 'string');
/** one of these lines: one he has not said yet, else the one that is longest ago. It is written down (the lines only, never what he was asked), so it also holds tomorrow. can(line) = how soon he could say it, 0 = not */
export function fresh(list, can) {
  const was = smallWas(), at = (x) => was.lastIndexOf(x), ok = list.filter((x) => !can || can(x) > 0); if (!ok.length) return ''; const young = ok.filter((x) => at(x) < 0), soon = can ? young.filter((x) => can(x) > 1) : [], from = soon.length ? soon : young;
  const pick = from.length ? from[Math.floor(Math.random() * from.length)] : ok.reduce((a, b) => (at(b) < at(a) ? b : a)); smallNow = was.filter((x) => x !== pick).concat(pick).slice(-120); safe(() => localStorage.setItem(SMALL_KEY, JSON.stringify(smallNow))); return pick;
}
const KINDS = [
  [/\b(?:calendar|planner|schedule|my day|tomorrow|tonight|this week|next week|appointments?|meetings?|agenda|shift|free (?:at|on))\b/, ['Checking your calendar.', 'Checking your day.', 'Let me see the day.', 'Looking at your planner.', 'Let me open your week.']],
  [/\b(?:accounts?|payout|atlas|evals?|drawdown|bots?|trad(?:es?|ing)|balance|pnl|profit|funded)\b/, ['Checking your accounts.', 'Let me read the numbers.', 'Pulling up the numbers.', 'Let me see where they stand.']],
  [/\b(?:weather|rain|snow|forecast|temperature|umbrella|jacket)\b/, ['Looking at the sky.', 'Checking the weather.', 'Let me look outside.']],
  [/\b(?:news|headlines?|happening in|market|stocks?)\b/, ['Reading the news.', 'Looking at the headlines.', 'Let me see what is new.']],
  [/\b(?:files?|documents?|folders?|obsidian|notes?)\b/, ['Let me find it.', 'Going through your notes.', 'Looking for it.']],
  [/\d.*\b(?:percent|times|plus|minus|divided|split|squared)\b|\b(?:how much is|calculate|convert|square root)\b/, ['Let me work that out.', 'Doing the sum.', 'Counting.']],
  [/^(?:write|draft|make|build|create|plan|design|summari[sz]e|translate|rewrite|compare)\b/, ['Working on it.', 'I am on it.', 'Starting now.', 'Let me put that together.']],
  [/\b(?:why|should i|you think|explain|opinion|worth it|better|how come)\b/, ['Let me think.', 'Thinking about it.', 'Let me think about that.', 'Hm. Let me think.']],
  [/^(?:who|what|where|when|which|how|is|are|was|were|did|does|do|can|tell me|find|search|look|show)/, ['Let me look.', 'Let me check.', 'Let me see.', 'Looking it up.', 'Checking now.', 'Looking now.', 'Let me look that up.', 'Let me find out.']],
], WAITS = ['One moment.', 'One second.', 'Give me a second.', 'Just a second.', 'A moment.', 'Hold on.', 'Hang on.', 'Bear with me.', 'Give me a moment.', 'Just a moment.', 'Two seconds.', 'Right, one moment.', 'I am looking.', 'Stay with me.', 'Let me get that.', 'One second, sir.', 'Right, let me see.', 'Okay, looking.', 'Okay, one second.', 'Getting it now.', 'Let me have a look.'];
const LONGER = ['Still working on it.', 'Almost there.', 'This takes a minute.', 'Still looking.', 'Nearly there.', 'Not long now.', 'Still on it.', 'A little longer.', 'It is taking its time.', 'Still reading.', 'I have not forgotten you.', 'A few seconds more.'], JOBS = ['On it.', 'Right away.', 'Working on it.', 'I am on it.', 'Doing it now.', 'Will do.', 'Starting now.'];
export const HERE = ['Go ahead.', 'I am listening.', 'Here.', 'Yes.', 'I am here.', 'Right here.', 'Listening, sir.', 'Yeah.', 'Talk to me.', 'Tell me.', 'All ears.', 'I am ready.', 'Say it.', 'With you.', 'Yes, sir.'];
export const BYES = ['Okay. Tap me any time.', 'Goodbye.', 'All right.', 'Talk soon.', 'Until later.', 'Okay.', 'Later.', 'Tap when you need me.', 'Take care.', 'Goodbye, sir.'], NIGHTS = ['Good night.', 'Sleep well.', 'Rest well.', 'Good night, sir.'];
const low = (t) => String(t || '').toLowerCase().replace(/[’']/g, '').replace(/[^\p{L}\p{N} ]+/gu, ' ').replace(/\s+/g, ' ').trim(), one = (t) => String(t || '').replace(/\s+/g, ' ').trim();
/** he only calls: "hey", "jarvis", "you there" */
export const isHail = (t) => /^(?:(?:hey|hi|hello|yo|hiya|oi|psst)(?: (?:there|man|again|buddy))?(?: jarvis)?|(?:ok |okay )?jarvis|(?:hey |hi |yo |hello |ok |okay )?(?:jarvis )?(?:are )?(?:you|u) (?:still )?(?:there|here|up|awake|listening|with me|on)(?: jarvis| man)?|(?:can|do) you hear me(?: jarvis| now)?)$/.test(low(t));
/** thanks: nothing is said back, he just listens on */
export const isThanks = (t) => /^(?:(?:ok|okay|great|cool|alright|all right|perfect|nice|awesome|good|got it|wonderful|sweet|yeah|no) )*(?:thanks|thank you|thank u|thx|cheers|appreciate it|i appreciate it|much appreciated)(?: (?:so much|very much|a lot|a bunch|man|bro|sir|jarvis|buddy|again|then|for (?:that|this|the help|your help)))*$/.test(low(t));
/** "okay", "got it", "cool": a nod, unless he was asked something */
export const isNod = (t) => /^(?:(?:ok|okay|cool|alright|all right|got it|nice|i see|makes sense|understood|fair enough|sweet|noted|gotcha|good to know|mhm|mm hm|uh huh|interesting|wow|oh)(?: |$))+$/.test(low(t) + ' ') && low(t) !== 'oh';
/** the rest of an answer he heard the short form of */
export const isMore = (t) => /^(?:(?:tell me |say |give me |read me |i want )?(?:some |a (?:bit|little) )?more(?: details?| about (?:that|it))?|(?:and )?(?:tell me |give me |read me |read )?the (?:rest|details|whole thing|long version)|(?:and )?what else|details)$/.test(low(t).replace(/^(?:jarvis|please|yes|yeah|ok|okay|and) /, '').replace(/ (?:please|jarvis)$/, ''));
/** a sentence that changes something: it is never asked a second time, even when he adds a word to it */
const CHANGES = /^(?:(?:jarvis|please|hey|ok|okay|can you|could you|will you|and|also|now|just|go ahead and) )*(?:add|put|note|write|remember|remind|save|send|text|message|email|mail|call|ring|book|schedule|create|make|delete|remove|cancel|clear|log|track|order|buy|post|set|start|turn|open|close|play|pause|mute|lock|wake|move|rename|mark|finish|complete|forget|dictate|yes|yeah|yep|sure|do it|confirm)\b/;
/** the small line that fits his question while the answer is being made. n = how many there were already */
export function small(q, n, can) {
  const t = low(q); if (n) return fresh(LONGER, can); if (CHANGES.test(t) && !/^(?:write|make|create)\b/.test(t)) return fresh(JOBS, can);
  const fits = KINDS.filter(([rx]) => rx.test(t)).slice(0, 2).map(([, l]) => l).concat([WAITS]), was = smallWas().slice(-34);
  for (const l of fits) { const now = l.filter((x) => was.indexOf(x) < 0), x = now.length ? fresh(now, can) : ''; if (x) return x; } return fresh(fits.flat(), can);
}
/** when the first small line is due, counted from his last word (since = how long ago that is). slow = this brain has been slow today: then he speaks up sooner. Not for a yes, a greeting or a thing done at once */
export function dueIn(q, since, slow) {
  const t = low(q); if (isHail(q) || isThanks(q) || /^(?:yes|yeah|yep|no|nope|nah|sure|ok|okay|do it|go ahead|confirm|cancel)\b.{0,14}$/.test(t)) return 3000; if (CHANGES.test(t) && !/^(?:write|make|create)\b/.test(t)) return 1500;
  return clamp(840 - since, slow ? 120 : since > 800 ? 220 : 380, 700);
}
/** the words of an answer, and a small line in front of them when they take their time. o = { q, due, can, over() -> true when nobody wants it any more, on(line), first() } */
export async function* withSmall(src, o) {
  const it = src[Symbol.asyncIterator](); let next = it.next(), due = o.due, n = 0, began = false;
  for (;;) {
    let t = 0; const got = await (due ? Promise.race([next, new Promise((ok) => { t = setTimeout(ok, due, 'late'); })]) : next); clearTimeout(t);
    if (got === 'late') { const line = o.over() ? '' : small(o.q, n++, o.can); due = line && n < 5 ? 6000 : 0; if (line) { o.on(line); yield { text: line + '\n' }; } continue; }
    if (got.done) return; const v = got.value, real = typeof v === 'string' ? v : v && v.text; if (!began && real) { began = true; due = 0; if (o.first) o.first(); } yield v; next = it.next();
  }
}
/** AN ANSWER THAT IS STILL BEING WRITTEN. words(d) = { text: all of it so far, private }, whole sentences only; reply(r) = the finished one. What it gives out (an async iterator) is what he says:
 *  the first sentences as they come, then what his short form still needs, then { more } = what was not said, for "more" */
export const ROOM = 420;
export function answerStream(pick) {
  const q = [], said = []; let wake = null, over = false, len = 0, odd = false; const put = (x) => { q.push(x); if (wake) { const w = wake; wake = null; w(); } }, key = (t) => low(t), list = (t) => allSentences(String(t || '').replace(/[*_`#]+/g, '').replace(/^\s*[•-]\s+/gm, '')).filter((s) => !/\bhow (?:can|may) i (?:help|assist)\b/i.test(s));
  const say = (s, priv) => { said.push(s); len += s.length; put({ text: s + '\n', private: !!priv }); }, same = (L) => said.every((s, i) => key(L[i]) === key(s));
  let done; const fin = new Promise((ok) => { done = ok; });
  return {
    done: fin, get said() { return said.length; },
    words(d) { if (over || odd || !d || typeof d.text !== 'string') return; const L = list(d.text); if (!same(L.slice(0, said.length)) || L.length < said.length) { odd = said.length > 0; return; } for (const s of L.slice(said.length)) { if (said.length && len + s.length > ROOM) break; say(s, d.private); } },
    /** -> nothing; r = { text, say, private, end, pending, quiet } */
    reply(r0) {
      if (over) return; const r = r0 || {}, short = r.quiet ? 'It is on your screen.' : r.say || r.speak || r.text || (said.length ? '' : 'It is on your screen.'), S = list(short), T = r.quiet ? [] : list(r.text || short); let from = -1;
      if (!said.length) { for (const s of S) { if (said.length && len + s.length > ROOM) break; say(s, r.private); } if (!said.length) say(one(short) || 'It is on your screen.', r.private); }
      else if (T.length >= said.length && same(T.slice(0, said.length))) { const last = S.length ? S.map(key).lastIndexOf(key(said[said.length - 1])) : -1; for (const s of last >= 0 ? S.slice(last + 1) : []) { if (len + s.length > ROOM) break; say(s, r.private); } }
      else { const had = new Set(said.map(key)); S.filter((s) => !had.has(key(s))).forEach((s) => say(s, r.private)); }          // it was written anew behind the scenes: what he has not heard yet
      const had = new Set(said.map(key)); T.forEach((s, i) => { if (had.has(key(s))) from = i; }); const more = T.slice(from + 1).join('\n'), other = from < 0 && T.length < 2;
      put({ text: '', more: other ? '' : more, private: !!r.private, end: r.end || r.control === 'stop', asks: !!r.pending || !!r.ask || r.intent === 'call_ask' }); over = true; done(r); put(null);
    },
    fail() { if (over) return; over = true; if (!said.length) put({ text: 'Something went wrong there. Ask me again.' }); done(null); put(null); },
    async *[Symbol.asyncIterator]() { for (;;) { while (q.length) { const x = q.shift(); if (!x) return; yield pick ? pick(x) : x; } await new Promise((ok) => { wake = ok; }); } },
  };
}
/** when he starts and stops talking, from the mic's own sound. feed(rms, ms, outRms, off) -> '' | 'start' | 'end'. While JARVIS speaks (outRms > 0) his voice in
    the mic is expected: only something clearly louder, for longer, counts (bargeMs: silent within a quarter of a second). off = a shorter end, after a cough */
export function createVad(opts) {
  const o = Object.assign({ min: 0.005, up: 3, onMs: 120, bargeMs: 170, offMs: 650, maxMs: 15000 }, opts || {});
  let floor = 0.003, on = false, run = 0, quiet = 0, len = 0, couple = 0.25, his = 0, since = 1e9; const low = [];
  return {
    /* a loud room (2027-01-01): the room = the quietest moment of the last second and a half, also while he talks; a voice must be near HIS loudness (a third of it) while he talks and for five seconds after */
    feed(rms, ms, out, off) {
      if (!(out > 0)) { low.push(rms); if (low.length * ms > 1500) low.shift(); if (low.length * ms > 600) floor = Math.min(...low); }
      since += ms; const thr = Math.min(0.06, Math.max(o.min, floor * (floor > 0.01 ? 1.8 : o.up), since < 5000 ? his * 0.32 : 0)), need = out > 0 ? Math.max(thr * 1.4, couple * out * 2.2, his * 0.3) : on ? Math.max(o.min * 0.7, floor * 1.5, his * 0.32) : thr, hot = rms > need; if (on && hot) his += (rms - his) * (rms > his ? 0.25 : 0.004);
      if (!on) {
        if (!hot) { if (out > 0.01) couple += (Math.min(1, rms / out) - couple) * 0.05; run = Math.max(0, run - ms * 2); return ''; }
        run += ms;
        if (run < (out > 0 ? o.bargeMs : o.onMs)) return '';
        on = true; quiet = 0; len = run; run = 0; if (since > 5000) his = rms; return 'start';
      }
      len += ms; quiet = hot ? 0 : quiet + ms;
      if (quiet < Math.min(o.offMs, off || 1e9) && len < o.maxMs) return '';
      on = false; run = 0; since = 0; return 'end';
    },
    talked: () => Math.max(0, len - quiet), still: () => quiet, on: () => on, reset() { on = false; run = 0; quiet = 0; len = 0; }, falseAlarm() { couple = Math.min(1.5, couple * 1.8); }, coupling: () => couple,
  };
}
const COMPANY = { groq: 'Groq', gemini: 'Google (Gemini)' };
/** how long he may be silent before his sentence is taken, by how it sounds so far (live/endings.js): a whole one, one that may go on, one that hangs in the air */
export const PATIENCE = { done: 450, unsure: 1100, open: 2500 }, HANGS = 1500, LONGEST = { ask: 40000, cut: 60000 }, DEAF = { start: 2500, words: 6000 }, NOISE = { open: 2000, fresh: 3000 };          // LONGEST = a turn that never pauses (a television) is sent at the next whole sentence, at the latest then; DEAF = the phone's dictation opened and nothing at all came from it
export function createConversation(deps) {
  const d = deps && typeof deps === 'object' ? deps : {}, win = d.win || (typeof window !== 'undefined' ? window : {}), doc = d.doc || win.document || null, nav = d.nav || win.navigator || {};
  const talker = d.talker, hearing = d.hearing || null, mic = d.mic || d.createMic({ mediaDevices: nav.mediaDevices }), vad = d.vad || createVad(d.vadOpts);
  const SR = d.SpeechRecognition !== undefined ? d.SpeechRecognition : win.SpeechRecognition || win.webkitSpeechRecognition || null;
  const ios = d.ios !== undefined ? !!d.ios : isIOS(nav.userAgent, nav.maxTouchPoints), quietMs = d.quietMs || 12000, store = d.storage !== undefined ? d.storage : safe(() => win.localStorage, null);
  let E = d.endings || null; if (!E && d.endings !== null) import('./live/endings.js?v=1').then((m) => { E = m; }, () => { /* without it a sentence ends where the phone says so, as before */ });
  const Q = { phase: 'off', ear: '', you: '', sure: '', said: '' }, can = (t) => (talker.can ? talker.can(t) : 1);
  // hold = he began to talk while JARVIS was speaking ('speak') or still thinking ('think'): JARVIS waits on the same word until it is clear what it was. carry = a question that has no answer yet
  let turn = 0, sess = 0, ctl = null, spoke = '', carry = '', asked = '', ring = [], rec = [], recMs = 0, rate = 48000, hold = '', rms = 0, evIn = 0, lastWord = 0, quietT = 0, sr = null, srHeard = false, srBad = 0, waitT = 0, endT = 0, note = '';
  const ears = d.ears || EAR; let bornT = 0, startT = 0, opened = 0, hung = 0; let asking = false, pre = '', taken = '', takenN = 0, skip = 0, parts = [], fill = [], times = [], noiseOf = 0, noiseN = 0;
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
    const my = ++sess; ++turn; Q.you = Q.said = ''; carry = hold = ''; srBad = 0; vad.reset(); drop();
    Q.ear = hearing && hearing.ready() && nav.mediaDevices && !d.noMic ? 'own' : SR ? 'phone' : '';
    session(!Q.ear ? 'playback' : ios && Q.ear === 'phone' ? 'auto' : 'play-and-record');          // an iPhone's dictation went deaf under 'play-and-record' (ear-state.js)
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
  function halt() { ++turn; if (ctl) safe(() => ctl.abort()); ctl = null; asking = false; talker.stop(); hold = carry = ''; }
  function end(why) { if (Q.phase === 'off') return; ++sess; halt(); release(); Q.ear = ''; set('off', { why: why || 'end', line: why === 'quiet' ? 'I stopped listening. Tap when you need me.' : '' }); }
  function lost(why) { if (Q.phase === 'off' || Q.phase === 'paused') return; ++sess; halt(); release(); set('paused', { why, line: why === 'call' ? 'Something else took the sound. Tap to go on.' : 'Paused. Tap to go on.' }); }
  const hide = (e) => { if ((e && e.type === 'pagehide') || (doc && doc.visibilityState === 'hidden')) lost('hidden'); };

  // ---------------------------------------------------------------- his turn
  const drop = () => { ring = []; rec = []; recMs = 0; parts = []; };
  function listen() {
    if (!Q.ear) { set('type', { why: 'mic' }); return; }
    hold = carry = pre = ''; parts = []; clearTimeout(waitT); if (Q.ear === 'phone') srHeard = false;
    set('listening'); armQuiet(); if (talker.warm) talker.warm([HERE, WAITS].map((l) => { const was = smallWas(), f = l.filter((x) => was.indexOf(x) < 0 && can(x) < 2); return f[0]; }).filter(Boolean));          // the next small lines are made now, while nobody waits
    if (Q.ear === 'phone') startRec();
  }
  // every ~20 ms of microphone sound
  function sound(pcm, r) {
    rate = r; let s = 0; for (let i = 0; i < pcm.length; i++) s += pcm[i] * pcm[i]; rms = Math.sqrt(s / pcm.length);
    if (Q.phase !== 'speaking') safe(() => { if (win.JBANDS) win.dispatchEvent(new CustomEvent('jarvis:bands', { detail: { bands: win.JBANDS(pcm, r) } })); });
    const p = Q.phase, ms = (pcm.length / r) * 1000; if (p === 'off' || p === 'starting' || p === 'paused' || p === 'type') return;
    const busy = !hold && (p === 'speaking' || (p === 'thinking' && asking)), aloud = busy && (p === 'speaking' || talker.speaking()); if (busy && (Q.ear === 'phone' ? !canCut() || (noiseOf === turn && noiseN > 1) : d.bargeIn === false)) return;
    const ev = vad.feed(rms, ms, aloud ? (talker.est() ? 0.1 : talker.rms()) : 0, hold && vad.talked() < 500 ? 350 : 0);
    if (Q.ear === 'phone') {
      if (busy && ev === 'start') { srHeard = false; if (sr && taken) { hold = 'think'; talker.pause(); clearTimeout(waitT); waitT = setTimeout(() => { if (hold && !srHeard) goOn(); }, NOISE.open); return; } cutIn(); startRec(); }          // the dictation is still open behind his sentence: it hears him itself
      else if (hold && ev === 'end' && !srHeard) { clearTimeout(waitT); waitT = setTimeout(() => { if (hold && !srHeard) goOn(); }, 700 + Math.min(1600, vad.talked())); }          // a cough brings no words: the answer goes on
      return;
    }
    if (vad.on() || ev === 'end') { rec.push(pcm); recMs += ms; } else { ring.push(pcm); while (ring.length * ms > 500) ring.shift(); }
    if (ev === 'start') { rec = ring.concat(rec); ring = []; clearTimeout(quietT); clearTimeout(waitT); if (busy) cutIn(); else { Q.you = Q.sure = one(parts.map((x) => x.t).join(' ')); set('hearing'); } }                    // the half second before he was noticed: his first word is whole
    else if (ev === 'end') heardAll();
  }
  function cutIn() { hold = Q.phase === 'speaking' ? 'speak' : 'think'; talker.pause(); set('hearing'); clearTimeout(waitT); if (Q.ear === 'phone') waitT = setTimeout(() => { if (hold && !srHeard) goOn(); }, NOISE.fresh); }
  function goOn() { const was = hold; hold = ''; noiseN = noiseOf === turn ? noiseN + 1 : 1; noiseOf = turn; const aloud = was === 'speak' || !!(spoke && !fill.includes(one(spoke))); clearTimeout(waitT); if (was === 'speak' || talker.speaking()) vad.falseAlarm(); if (!(taken && was === 'think')) stopRec(); if (talker.resume()) set(aloud ? 'speaking' : 'thinking'); else if (!asking) listen(); else set('thinking'); }             // a cough, or his own echo: the answer goes on where it was
  /** a piece of sound is over. His words come back a moment later; pieces that belong to one sentence are put together in their order */
  async function heardAll(by) {
    const pieces = rec, ms = vad.talked(), s0 = sess, was = turn, me = { t: '', ok: false }; rec = []; recMs = 0; if (!pieces.length) return; lastWord = Date.now() - vad.still(); parts.push(me); const mine = parts, all = () => one(mine.map((x) => x.t).join(' '));
    if (ms < 180) me.ok = true; else {
      if (!hold) set('thinking'); let r = null;
      try { r = await hearing.hear(d.wavOf(pieces, rate), { ms, onwho: tellWho }); } catch (_) { r = null; }
      if (s0 !== sess || mine !== parts || was !== turn) return;
      if (!r) {                                                         // no company could write it down
        if (hold) { talker.stop(); hold = ''; } parts = [];
        if (SR) { Q.ear = 'phone'; if (ios) mic.close(); note = 'I am using the phone\'s own dictation now. Say that again.'; listen(); } else set('type', { line: 'I cannot hear you right now (the free limit or no signal). Type to me.' });
        return;
      }
      me.t = r.text; me.ok = true;
    }
    if (mine.some((x) => !x.ok) || (vad.on() && !by && mine.length < 4)) return;                     // he talks again, or an earlier piece is not written down yet: the last one of them decides
    const t = all(); if (!t || (hold && isEcho(t, spoke))) { parts = []; if (hold) goOn(); else listen(); return; }
    if (by || !E || E.ending(t) !== 'open' || atOnce(t)) { heard(t); return; }
    Q.you = Q.sure = t; set('hearing'); clearTimeout(waitT); waitT = setTimeout(() => { if (mine === parts && !vad.on()) heard(t); }, me.t ? HANGS : 700);          // it hangs in the air: he is given the time to finish it
  }
  const atOnce = (t) => isBye(t) || isHush(t) || isThanks(t) || isHail(t) || isMore(t) || !!voiceCommand(t);
  function heard(text) {
    const was = hold; hold = ''; clearTimeout(quietT); clearTimeout(waitT); clearTimeout(endT); parts = []; if (was || talker.busy()) talker.stop();
    const quiet = () => { ++turn; if (ctl) safe(() => ctl.abort()); ctl = null; asking = false; Q.you = text; listen(); };
    if (isBye(text) || (!was && /^stop$/.test(bare(text)))) { Q.you = text; bye(text); return; }
    if (isHush(text) || isThanks(text)) { quiet(); return; }
    if (was !== 'think' && isNod(text) && !(lastSaid && (lastSaid.asks || /\?/.test(lastSaid.text.slice(-160))))) { quiet(); return; }                // a nod is no question
    if (was !== 'think' && isHail(text)) { Q.you = text; think(text, { text: fresh(HERE, can) || 'Here.', small: true }); return; }
    if (was !== 'think' && command(text)) return;
    think(was === 'think' && carry ? carry + ' ' + text : text);          // he was not finished: the two halves are one question
  }
  // about the talking itself: done here at once, no question asked. true = it was one
  let lastSaid = null;
  /** what was left unsaid when he cut in, without the small line in front of it */
  const rest = () => { const r = talker.rest(); if (!r) return null; let t = one(r.text); for (const f of fill) if (t.startsWith(f)) t = t.slice(f.length).trim(); return t ? { text: t, private: r.private } : null; };
  /** the rest of a long answer, a part at a time */
  function more(text) { if (!lastSaid || !lastSaid.more) return false; const l = allSentences(lastSaid.more), now = [], priv = lastSaid.private; while (l.length && (!now.length || now.join(' ').length + l[0].length < ROOM * 1.5)) now.push(l.shift()); lastSaid = { text: now.join(' '), private: priv, more: l.join('\n') }; think(text, { text: now.join('\n'), private: priv }); return true; }
  function command(text) {
    const c = voiceCommand(text), left = rest(), v = settings(); if (!c) { if (!isMore(text)) return false; if (left) { think(text, left); return true; } return more(text); }
    if (c.do === 'hush' || c.do === 'pause') { ++turn; if (ctl) safe(() => ctl.abort()); ctl = null; asking = false; Q.you = text; listen(); return true; }        // quiet, and he listens. "go on" picks it up again
    if (c.do === 'skip') { if (!left) return false; const l = allSentences(left.text); if (c.by > 0) l.shift(); think(text, { text: l.join(' ') || 'That was all of it.', private: left.private }); return true; }
    if ((c.do === 'mic' || c.do === 'out') && d.pickDevice) { think(text, d.pickDevice(c.do, c.to).then(async (line) => { if (c.do === 'mic' && mic.live()) { mic.close(); await openMic(); } return { text: line }; })); return true; }
    if (c.do === 'goon') { if (!left) return more(text); think(text, left); return true; }
    if (c.do === 'full') { fullVoice(true); think(text, { text: 'I am getting it. Stay on Wi-Fi until it is here.' }); return true; }
    if (c.do === 'name') { think(text, { text: teach(c.word, c.as) }); return true; }
    const slower = (by) => setVoice({ speed: Math.round((v.speed + by) * 100) / 100 });
    if (c.do === 'repeat') { if (!lastSaid) { think(text, { text: "I haven't said anything yet." }); return true; } if (c.slow) slower(-0.12); think(text, lastSaid); return true; }
    const then = (line) => think(text, left ? { text: line + ' ' + left.text, private: left.private } : { text: line });       // cut in mid-answer: he goes on with it in the new way
    if (c.do === 'speed' || c.do === 'soft') { then(tune(c)); return true; }
    const all = Object.keys(VOICES); setVoice({ voice: c.to || all[(all.indexOf(v.voice) + 1) % all.length] }); then('This is my voice now.'); return true;
  }
  async function bye(text) {
    const my = ++turn, s0 = sess; stopRec(); if (ctl) safe(() => ctl.abort()); ctl = null; asking = false; Q.said = d.byeLine || (/\bnight\b/.test(low(text)) ? fresh(NIGHTS, can) : fresh(BYES, can)) || 'Okay. Tap me any time.'; set('speaking', { line: '' });
    await Promise.race([talker.speakStream(Q.said, {}), new Promise((ok) => setTimeout(ok, 6000))]);
    if (my === turn && s0 === sess) end('bye');
  }

  // ---------------------------------------------------------------- the phone's own dictation (no key)
  const clock = (ms) => { if (typeof d.onclock === 'function') safe(() => d.onclock(ms > 600 ? ms : 0)); };
  function closeEar() { clearTimeout(startT); const r = sr; sr = null; taken = ''; skip = 0; if (r) safe(() => (r.abort ? r.abort() : r.stop())); }
  function stopRec() { clearTimeout(endT); closeEar(); }
  const count = (t) => one(t).split(' ').filter(Boolean).length;
  /** his sentence is whole. On a computer the dictation stays open behind it until JARVIS makes a sound: when he only took a breath, the rest still arrives */
  function mine(t, shut) {
    clearTimeout(endT); clearTimeout(waitT); clock(0); bornT = 0; lastWord = evIn || Date.now(); srBad = 0;
    if (hold && isEcho(t, spoke)) { stopRec(); goOn(); return; }
    if (sr && sr.continuous && !d.loud && !shut) { taken = low(t); takenN = count(t); } else closeEar();
    heard(t);
  }
  /** nothing new for a while: is he done? As long as the microphone beside the dictation still hears him, he is not */
  function silence() { if (Q.phase !== 'hearing' || !Q.you) return; if (mic.live() && vad.on() && vad.still() < 200 && Date.now() - evIn < 1800) { endT = setTimeout(silence, 120); return; } mine(Q.you); }
  /** the phone opened its dictation and is silent: no start, or sound and never a word. Once it worked in this talk a new one is opened by itself; before that the phone may still be asking him for the microphone, so he is only told */
  function watch(r, ms) { clearTimeout(startT); startT = setTimeout(() => { if (sr !== r || Q.phase !== 'listening') return; if (!opened && ms === DEAF.start) { set('listening', { line: 'Tap Allow if your phone asks. Else tap the button once.' }); return; } if (ios) { if (ms === DEAF.words && !ears.silent()) return; if (ms === DEAF.words || ++hung > 1) { gone(); return; } } else if (++hung > 3) { lost('tap'); return; } startRec(); }, ms); }
  /** this phone gives no more words in this launch: no loop of new ears, he is told and goes another way */
  function gone() { ears.mark(); release(); Q.ear = ''; set('type', { why: 'deaf' }); }
  function startRec(on) {                                               // on = he is still in his sentence, only the ear closed
    if (on) closeEar(); else { stopRec(); pre = ''; bornT = 0; Q.you = Q.sure = ''; }
    let best = '', was = '', full = ''; const seen = () => (skip ? full.split(' ').slice(skip).join(' ') : full), r = safe(() => new SR(), null); if (!r) { Q.ear = ''; set('type', { why: 'mic' }); return; }
    sr = r; r.lang = 'en-US'; r.interimResults = true; r.continuous = !ios; r.maxAlternatives = 1;
    r.onstart = r.onaudiostart = () => { if (sr !== r) return; opened = 1; if (ios && !best && !pre) watch(r, DEAF.words); else clearTimeout(startT); }; r.onspeechstart = () => { if (sr !== r || best) return; clearTimeout(startT); if (!ios) watch(r, DEAF.words); };
    r.onresult = (e) => {
      if (sr !== r) return; clearTimeout(startT); opened = 1; hung = 0; ears.words();
      let fin = '', mid = ''; const l = (e && e.results) || [];
      for (let i = 0; i < l.length; i++) { const x = l[i] && l[i][0]; if (x) { if (l[i].isFinal) fin += x.transcript + ' '; else mid += x.transcript + ' '; } }
      best = one(fin + mid); if (!best) return; full = one(pre + ' ' + best);
      if (taken) {                                                     // his sentence was taken already
        const now = low(seen()), strict = now.startsWith(taken + ' '), again = asking && !!carry; if (!strict && !(again && count(now) > count(taken) && now.split(' ')[0] === taken.split(' ')[0])) return;
        if (!again) skip += takenN; taken = ''; ++turn; if (ctl) safe(() => ctl.abort()); ctl = null; asking = false; hold = carry = ''; talker.stop();          // he goes on: what is not answered yet is one question with it, what is done stays done
      }
      const all = seen(); if (!all) return; srHeard = true; clearTimeout(quietT); Q.you = all; Q.sure = skip ? all : one(pre + ' ' + fin); const sure = !mid.trim() && !!fin.trim();
      if (low(all) !== was) {
        was = low(all); evIn = Date.now(); clearTimeout(endT); bornT = bornT || evIn; const age = evIn - bornT; if (age > LONGEST.cut || (age > LONGEST.ask && E && E.ending(all) !== 'open')) { mine(all, true); return; }
        if (E) { const p = ios && isHail(all) ? 650 : E.patience(all, PATIENCE); endT = setTimeout(silence, p); clock(p); }
      } else if (Q.phase === 'hearing' && !sure) return;
      set('hearing'); if (sure && (!E || E.ending(all) === 'done' || atOnce(all))) mine(all);
    };
    const over = (err) => {
      if (sr !== r) return; sr = null; if (taken) return;
      if (best) { pre = seen(); skip = 0; if (!E) mine(pre); else if (!/not-allowed/.test(err)) startRec(true); return; }          // the phone closed its ear in the middle of his sentence: it is opened again, the clock goes on
      if (pre) return;
      if (err === 'not-allowed' || err === 'service-not-allowed') { if (srBad++ || !ios) { lost('mic'); return; } lost('tap'); return; }      // iOS wants a tap for this turn
      if (err === 'network' || err === 'audio-capture') { release(); Q.ear = ''; set('type', { why: 'mic', line: 'The phone\'s dictation is not working right now. Type to me.' }); return; }
      if (hold) { goOn(); return; }
      if (Q.phase === 'listening' || Q.phase === 'hearing') { const my = turn, s0 = sess; setTimeout(() => { if (s0 === sess && my === turn && !sr && Q.phase === 'listening') startRec(); }, 300); }
    };
    r.onerror = (e) => over((e && e.error) || 'error'); r.onend = () => over('');
    ears.opened(); if (ios) session('auto'); watch(r, DEAF.start); try { r.start(); } catch (_) { over('not-allowed'); }
  }

  // ---------------------------------------------------------------- his answer
  async function* wordsOf(x) {                                          // a string, a reply, an iterator, or a promise of one
    const v = await x;
    if (v && v[Symbol.asyncIterator]) { yield* v; return; }
    if (v && typeof v !== 'string' && v[Symbol.iterator]) { for (const y of v) yield typeof y === 'string' ? y + '\n' : { ...y, text: ((y && y.text) || '') + '\n' }; return; }      // finished lines
    if (typeof v === 'string') { yield v; return; }
    const t = v && (v.say || v.speak || v.text);
    yield { text: String(t || 'Sorry, something went wrong there. Ask me again.'), private: !!(v && v.private), end: (v && v.end) || false };
  }
  // his question; `own` = words he already has (go on, say that again): no brain is asked
  async function think(text, own) {
    const my = ++turn, s0 = sess, t0 = Date.now(), mineNow = () => my === turn && s0 === sess; if (!taken) stopRec(); clearTimeout(quietT); if (ctl) safe(() => ctl.abort());
    ctl = new AbortController(); asking = true; asked = own ? '' : text; carry = own || CHANGES.test(low(text)) ? '' : text; Q.you = text; Q.said = ''; spoke = ''; fill = []; let last = false;
    set('thinking');
    const answer = own ? null : Promise.resolve().then(() => d.answer(text, { signal: mineNow() && ctl ? ctl.signal : undefined })), full = { text: '', private: false, more: '', asks: false };
    const mid = times.slice().sort((a, b) => a - b)[times.length >> 1], src = own ? wordsOf(own.then ? own : { text: own.text, private: own.private }) : withSmall(wordsOf(answer), { q: text, due: dueIn(text, t0 - Math.min(t0, lastWord || t0), times.length ? mid > 900 : undefined), can, over: () => !mineNow() || !!hold, on: (l) => { fill.push(l); }, first: () => { if (!mineNow()) return; carry = ''; times = times.concat(Date.now() - t0).slice(-5); } });
    const words = (async function* () { for await (const x of src) { const t = typeof x === 'string' ? x : x && x.text; if (x && x.end) last = x.end; if (x && x.more) full.more = x.more; if (x && x.asks) full.asks = true; if (!fill.includes(one(t))) full.text += t || ''; if (x && x.private) full.private = true; yield x; } })();
    if (!own) lastSaid = full;
    const quietMic = !!d.loud && mic.live();
    const r = await talker.speakStream(words, { onstart: () => { if (my !== turn) return; stopRec(); if (quietMic) { mic.close(); session('playback'); } },
      onsentence: (s) => { if (my !== turn) return; spoke += ' ' + s; Q.said = s; if (hold) return; if (fill.includes(one(s)) && !full.text) set('thinking', { line: '' }); else { carry = ''; set('speaking'); } } });
    if (!mineNow()) return;
    if ((r.why === 'off' || r.why === 'silent') && answer) { const a = await answer.catch(() => null); if (a && a.done && a.done.then) await a.done; if (!mineNow()) return; if (a && a[Symbol.asyncIterator] && !full.text) for await (const x of a) { full.text += (x && x.text) || ''; if (x && x.end) last = x.end; } if (!mineNow()) return; }          // no sound: the answer is waited for, it stands on the screen
    ctl = null; asking = false; full.text = full.text.trim();
    if (hold) return;                                                 // he is talking right now: his words decide
    if (r.why === 'blocked') { lost('tap'); return; }
    if (!r.said.length) { Q.said = full.text; note = Q.said ? 'My voice did not come. The answer is on the screen.' : 'I could not say that one. Ask me again.'; }
    if (last) { end(typeof last === 'string' ? last : 'end'); return; }          // a reply may say why it was the last one: 'handoff' = a call wants the microphone now
    if (quietMic) { session('play-and-record'); try { await openMic(); } catch (_) { if (my === turn) lost('mic'); return; } if (my !== turn) return; }
    listen();
  }
  /** the one button, inside the tap */
  function tap() {
    const p = Q.phase;
    if (p === 'off' || p === 'paused') return start();
    if (p === 'type') { talker.unlock(); return start(); }
    if (p === 'speaking' || p === 'thinking') { halt(); vad.reset(); drop(); stopRec(); talker.unlock(); if (d.loud && Q.ear === 'own' && !mic.live()) { session('play-and-record'); openMic().then(listen, () => lost('mic')); } else listen(); return true; }
    if (p === 'hearing') {                                             // "send it now"
      if (Q.ear !== 'own') { if (Q.you) mine(Q.you); else if (sr) safe(() => sr.stop()); return true; }
      const t = one(parts.map((x) => x.t).join(' ')); if (rec.length) { heardAll(true); vad.reset(); } else if (t) heard(t); return true;
    }
    end('tap'); return true;                                           // starting or listening: a tap ends it
  }
  /** the big button. What he said until now is the question, whatever the room does; while JARVIS talks it cuts in; while he only listens it opens a fresh ear. It never ends the talk and never throws a word away */
  function send() {
    const p = Q.phase; if (p === 'starting') return true; if (p !== 'hearing' && p !== 'listening') return tap();
    if (Q.ear !== 'own') { if (Q.you) { mine(Q.you, true); return true; } if (hold) goOn(); else if (ears.silent()) gone(); else { talker.unlock(); startRec(); set('listening', { line: 'I did not catch a word. Say it again.' }); armQuiet(); } return true; }
    const t = one(parts.map((x) => x.t).join(' ')); if (rec.length) { heardAll(true); vad.reset(); } else if (t) heard(t); else { vad.reset(); set('listening', { line: 'I did not catch a word. Say it again.' }); armQuiet(); } return true;
  }
  function submit(text) { const t = String(text || '').trim(); if (!t) return; if (Q.phase === 'off' || Q.phase === 'type') talker.unlock(); halt(); stopRec(); drop(); vad.reset(); lastWord = Date.now(); think(t); }
  return { start, tap, send, end: () => end('end'), submit, hears: (t) => { halt(); lastWord = Date.now(); heard(String(t || '')); }, phase: () => Q.phase, active: () => Q.phase !== 'off', sound,
    stats: () => ({ phase: Q.phase, ear: Q.ear, mic: mic.live(), you: Q.you, said: Q.said, voice: talker ? talker.voice() : '', coupling: +vad.coupling().toFixed(3) }) };
}
export default createConversation;
