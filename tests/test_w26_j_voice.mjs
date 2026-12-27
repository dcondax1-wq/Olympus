// JARVIS's voice (12-26, lane j-voice): node tests/test_w26_j_voice.mjs   (a few seconds, no network, no browser)
//  a. 60 real lines with numbers, dates, prices, files read the way a person says them; nothing left as a symbol or a digit
//  b. the whisper: the hum is gone, the length and the pauses stay          c. the ready-made lines: every voice has all of them, short, whole
//  d. the studio: his pick, the night hours, the phone voice closest to the pick, the opener only where it fits
//  e. the speaker: "Alright." first, then the answer, words offsets untouched; a cut answer ends at a sentence; stop tells the page
//  f. the talk: go on, say that again, slower, whisper, another voice, and "Let me look" when thinking is long
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
const J = new URL('../tools/web_public/jarvis/', import.meta.url), imp = (f) => import(new URL(f, J).href);
let ok = 0, bad = 0; const ck = (n, v, i) => { if (v) ok++; else { bad++; console.log('FAIL ' + n + '  ' + JSON.stringify(i === undefined ? null : i)); } };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const { speechText: say } = await imp('speech-text.js');

// a ------------------------------------------------------------------------------------------------
const L = [["Trades 9:30-11:00 AM.", 'Trades nine thirty to eleven AM.'], ['Open 24/7.', 'Open twenty-four seven.'], ['63¢ yes, 1¢ no', 'Sixty-three cents yes, one cent no.'], ['Q3 2026 sales', 'Third quarter twenty twenty-six sales.'],
  ['payout by 1/5.', 'Payout by January the fifth.'], ['1/5 accounts', 'One out of five accounts.'], ['on 3/5 accounts', 'On three out of five accounts.'], ['Room: $1,025 / $2,000.', 'Room is at a thousand and twenty-five dollars out of two thousand dollars.'],
  ['Call 828-555-0134', 'Call eight two eight, five five five, zero one three four.'], ['call (828) 555-0134 now', 'Call eight two eight, five five five, zero one three four now.'], ['the $3,000 goal', 'The three thousand dollar goal.'], ['a $750 website', 'A seven hundred and fifty dollar website.'], ['a $100 fee', 'A one hundred dollar fee.'],
  ['the 200-day average', 'The two hundred day average.'], ['the 10Y yield', 'The ten year yield.'], ['EMA20 + MACD', 'E M A twenty and mack D.'], ['v2.1 is out', 'Version two point one is out.'], ['Nasdaq-100', 'Nasdaq one hundred.'], ['S&P 500', 'S and P five hundred.'],
  ['See docs/ACCOUNT_RULES.md', 'See the account rules file.'], ['Mon-Fri, 8-5', 'Monday to Friday, eight to five.'], ['Closed on Sat.', 'Closed on Saturday.'], ['1:3 risk', 'One to three risk.'], ['at 9:30', 'At nine thirty.'], ['9:05', 'Nine oh five.'], ['A+ setup', 'A plus setup.'], ['B- grade', 'B minus grade.'],
  ['CPI 2.7% vs 2.9% est.', 'C P I two point seven percent versus two point nine percent expected.'], ['up 3% YoY', 'Up three percent year over year.'], ['$1.2M', 'One point two million dollars.'], ['4.5B shares', 'Four point five billion shares.'], ['PF 1.50', 'Profit factor one point five.'], ['2.00', 'Two.'],
  ['±$200', 'Plus or minus two hundred dollars.'], ['>= $50', 'At least fifty dollars.'], ['< 5 trades', 'Under five trades.'], ['0.5R', 'Half an R.'], ['1.5R', 'One and a half R.'], ['20 mph', 'Twenty miles an hour.'], ['+298.50 pts', 'Plus two hundred and ninety-eight point five points.'], ['n=212', 'N equals two hundred and twelve.'],
  ['ATLAS: +$204 today', 'Atlas, up two hundred and four dollars today.'], ['LIT: -$310.', 'Lit, minus three hundred and ten dollars.'], ['NQ1! on 5m', 'N Q on five minutes.'], ['RSI 71', 'R S I seventy-one.'], ['12 bps', 'Twelve basis points.'], ['Meet Joe St. 5', 'Meet Joe St. Five.'],
  ['$91.80', 'Ninety-one dollars and eighty cents.'], ['6:45 PM', 'Six forty-five PM.'], ['25,012.25 stop', 'Twenty-five oh twelve and a quarter stop.'], ['Tue Jan 5', 'Tuesday January the fifth.'], ['2026-12-26', 'December the twenty-sixth, twenty twenty-six.'], ['You have $599 left', 'You have five hundred and ninety-nine dollars left.'], ['You have made $20', "You've made twenty dollars."], ['the VIX is up', 'The vix is up.'], ['SMT on 1H bars', 'S M T on one hour bars.'], ['sweep = 0.5 ATR', 'Sweep is zero point five A T R.'], ['my pnl', 'My P and L.'], ['Zlarior 50K: $20 room ATLAS funded: +$429, $546 room Rapid EOD 25K #2: $5', 'Zlarior fifty K is at twenty dollars room. Atlas funded, up four hundred and twenty-nine dollars, five hundred and forty-six dollars room. Rapid end of day twenty-five K number two, five dollars.'], ['3 trades/wk', 'Three trades a week.']];
for (const [a, b] of L) ck('a. ' + a, say(a) === b, say(a));
ck('a. nothing left as a symbol or digit', L.every(([a]) => !/[$%&@#*_~|<>=\d¢±]/.test(say(a))));

// b ------------------------------------------------------------------------------------------------
const { whisper, voicing } = await imp('voice-whisper.js');
{ const R = 24000, x = new Float32Array(R); let ph = 0; for (let i = 0; i < R; i++) { ph += 120 / R; const on = i > R * 0.7 && i < R * 0.8 ? 0 : 1; let s = 0; for (let k = 1; k < 20; k++) s += Math.sin(2 * Math.PI * ph * k) / k * (k === 5 || k === 10 ? 2 : 0.6); x[i] = s * 0.12 * on; }
  const y = whisper(x, R, { breath: 1, gain: 1 }), z = whisper(x, R, { breath: 0.5, gain: 0.55 }), rms = (v, a, b) => Math.sqrt(v.slice(a, b).reduce((s, q) => s + q * q, 0) / (b - a));
  ck('b. a full whisper does not hum', voicing(x, R) > 0.9 && voicing(y, R) < 0.45 && voicing(z, R) < voicing(x, R) , [voicing(x, R), voicing(z, R), voicing(y, R)]);
  ck('b. same length, the pause stays a pause, never clipped', y.length === x.length && rms(y, R * 0.72, R * 0.78) < rms(y, 0, R * 0.5) * 0.05 && y.every((v) => Math.abs(v) <= 1) && z.every(Number.isFinite)); }

// c ------------------------------------------------------------------------------------------------
const man = JSON.parse(fs.readFileSync(new URL('voices/clips.json', J), 'utf8')), src = JSON.parse(fs.readFileSync(new URL('../tools/jarvis_voice/lines.json', import.meta.url), 'utf8'));
for (const [id, v] of Object.entries(man.voices)) {
  const size = fs.statSync(fileURLToPath(new URL('voices/' + v.file, J))).size;
  ck(`c. ${id}: every line of lines.json, in one file under 400 KB`, v.clips.map((c) => c.text).join('|') === src.lines.map((l) => l.text).join('|') && size === v.bytes && size < 4e5 && v.clips.every((c, i) => c.at === (i ? v.clips[i - 1].at + v.clips[i - 1].len : 0) && c.ms > 200 && c.ms < 11000), [size]);
  ck(`c. ${id}: openers are under 1.5 s`, v.clips.filter((c) => c.role === 'open').every((c) => c.ms < 1500));
}

// d ------------------------------------------------------------------------------------------------
globalThis.document = undefined;
const St = await imp('voice-studio.js'), T = await imp('tts.js');
const mem = () => { const m = new Map(); return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) }; };
const V = (name, lang, uri) => ({ name, lang, voiceURI: uri || name, localService: true });
const phones = [V('Samantha', 'en-US'), V('Ava (Premium)', 'en-US'), V('Daniel', 'en-GB'), V('Evan (Enhanced)', 'en-US'), V('Zarvox', 'en-US'), V('Thomas', 'fr-FR')];
ck('d. the phone voice follows the pick', ['george', 'michael', 'heart'].map((p) => St.phoneVoiceFor(p, phones, T.voiceScore).name).join() === 'Daniel,Evan (Enhanced),Ava (Premium)', ['george', 'michael', 'heart'].map((p) => St.phoneVoiceFor(p, phones, T.voiceScore).name));
const files = async (u) => { const n = u.split('/').pop().split('?')[0], b = fs.readFileSync(new URL('voices/' + n, J)); return { ok: true, json: async () => JSON.parse(b), arrayBuffer: async () => b.buffer.slice(b.byteOffset, b.byteOffset + b.length) }; };
const mk = (x) => { const o = x || {}, made = []; const neural = { downloadedBefore: () => o.had !== false, state: () => 'ready', ready: () => o.ready !== false, start: async () => true, waitMs: () => Infinity, rtf: () => 1.6, fits: () => true, progress: () => ({ pct: 100 }), error: () => '', split: (t) => t.match(/[^.!?]+[.!?]/g).map((s) => ({ text: s.trim(), pause: 0 })), synth: async (t) => { made.push(t); const b = new Blob([new Uint8Array(100)], { type: 'audio/wav' }); b.dur = 20; b.text = t; return b; }, timeoutFor: () => 5000,
  descriptor: () => ({ id: 'kokoro', key: 'x', maxChars: 220, queueAll: true, split: (t) => t.match(/[^.!?]+[.!?]/g).map((s) => ({ text: s.trim(), pause: 0 })), synth: async (t) => { made.push(t); const b = new Blob([new Uint8Array(100)], { type: 'audio/wav' }); b.dur = 20; b.text = t; return b; } }) };
  const s = St.createStudio({ storage: o.store || mem(), win: {}, fetch: files, base: 'x/', neural, player: o.player || { play: async () => {}, stop() {}, unlock() {} }, hour: () => (o.hour === undefined ? 12 : o.hour) }); s.made = made; return s; };
{ const s = mk({ hour: 23 }), d = mk({ hour: 12 }), e = mk({ hour: 7 }), f = mk({ hour: 6 }); ck('d. night is 10 PM to 7 AM, soft; "On" whispers all day; "Off" never', s.quiet() === 'soft' && f.quiet() === 'soft' && d.quiet() === '' && e.quiet() === '' && (d.set({ night: 'on' }), d.quiet() === 'whisper') && (s.set({ night: 'off' }), s.quiet() === ''));
  const c = f.phoneCfg(phones, T.voiceScore); ck('d. the phone voice is quieter and slower at night', c.volume === 0.5 && c.rate < 1 && c.voice === 'Daniel', c); }
{ const store = mem(); store.setItem('jarvis.voiceCfg', '{"voice":"Ava (Premium)","rate":1.1}'); const s = mk({ store }); const was = s.phoneCfg(phones, T.voiceScore).voice; s.set({ person: 'michael' }); const n = s.phoneCfg(phones, T.voiceScore); ck('d. an old phone pick counts until he picks a person; his speed stays', was === 'Ava (Premium)' && n.voice === 'Evan (Enhanced)' && n.rate === 1.1, [was, n]);
  store.setItem('jarvis.voiceStudio', 'not json'); ck('d. broken settings are the defaults', s.get().person === 'george' && s.get().speed === 1); }
ck('d. the opener only before a real sentence', St.wantsOpener('You have five hundred dollars of room left.') && !St.wantsOpener('Good evening.') && !St.wantsOpener("Here's what I found in your three accounts today.") && !St.wantsOpener('Yes, it is still open until four today.'));
{ const s = mk({ had: false, ready: false }); await s.clip('open'); ck('d. never downloaded: the phone speaks, no surprise voice', s.cloud({ text: 'Good evening.', len: 13 }) === null); }

// e ------------------------------------------------------------------------------------------------
globalThis.SpeechSynthesisUtterance = class { constructor(t) { this.text = t; } };
const phoneSynth = (log) => ({ getVoices: () => phones, cancel() {}, speak(u) { log.push(u); setTimeout(() => { if (u.onstart) u.onstart({}); setTimeout(() => u.onend && u.onend({}), 3); }, 1); } });
{ const played = [], s = mk({ player: { play: async (b) => { played.push(b.text); await wait(5); }, stop() {}, unlock() {} } }); await s.clip('Good evening.');
  const said = [], sp = T.createSpeaker({ synth: phoneSynth(said), studio: s }), at = [];
  const r = await new Promise((done) => { const h = sp.speak('ATLAS has $599 of room today. It needs $949 more.', { onboundary: (i) => at.push(i), onend: () => done(h) }); });
  ck('e. a ready-made opener, then the whole answer in order, nothing by the phone', played.length === 3 && man.voices.george.clips.some((c) => c.role === 'open' && c.text === played[0]) && /^Atlas has five hundred/.test(played[1]) && /^It needs/.test(played[2]) && !said.length, played);
  ck('e. the opener moves no caption word', at[0] === 0 && at.every((x, i) => !i || x >= at[i - 1]) && at[at.length - 1] <= r.text.length, at);
  ck('e. the first word was timed', s.lastFirst() && s.lastFirst().by === 'kokoro' && s.lastFirst().ms < 200, s.lastFirst());
  { const n = s.made.length; played.length = 0; await new Promise((done) => sp.speak('ATLAS has $599 of room today. It needs $949 more.', { onend: done })); ck('e. the same answer again: from memory, at once, no opener', s.made.length === n && played.length === 2, [n, s.made, played]);
    const okp = await s.premake('The jobs report is out at 8:30 AM. Nothing else today.'), n2 = s.made.length; played.length = 0; await new Promise((done) => sp.speak('The jobs report is out at 8:30 AM. Nothing else today.', { onend: done })); ck('e. a briefing made ahead', okp && s.made.length === n2 && played.length === 2, [okp, played]); }
  played.length = 0; await new Promise((done) => sp.speak('Good evening.', { onend: done })); ck('e. an everyday line is the ready-made one: no opener, nothing made', played.join() === 'Good evening.' && s.made.indexOf('Good evening.') < 0, played);
  let ended = 0; sp.speak('This one is stopped by him in the middle of it.', { onend: () => ended++ }); await wait(2); const was = sp.stop(); await wait(30); ck('e. stop: silent, and the page is told once', was && ended === 1 && !sp.speaking, ended); }
{ const said = [], s = mk({ had: false, ready: false, hour: 23 }), sp = T.createSpeaker({ synth: phoneSynth(said), studio: s }); await new Promise((done) => sp.speak('Room is $1,025 / $2,000.', { onend: done }));
  ck('e. the phone voice says the same human words, softly at night', said[0].text === 'Room is a thousand and twenty-five dollars out of two thousand dollars.' && said[0].volume === 0.5 && said[0].voice.name === 'Daniel', said.map((u) => [u.text, u.volume])); }
const long = 'A sentence that is long enough to matter here. '.repeat(12) + 'And then it was cut in the mid'; ck('e. an answer cut by the page ends at its last whole sentence', /here\.$/.test(T.wholeSentences(long).trim()) && T.wholeSentences('Short and cut') === 'Short and cut');

// f ------------------------------------------------------------------------------------------------
const M = await imp('voice-mode.js'), E = await imp('voice-engines.js'), Snd = await imp('voice-sounds.js');
const C = { 'Go on.': 'goon', 'keep going': 'goon', 'say that again': 'repeat', 'Say that again slower': 'repeat', 'slower please': 'speed', 'speak a little faster': 'speed', "you're too fast": 'speed', whisper: 'night', 'normal voice': 'night', "use Michael's voice": 'voice', 'change your voice': 'voice',
  'how are my accounts': '', 'continue the lesson about order flow': '', 'is george a client': '', 'what is my speed goal': '', 'who said that again': '' };
for (const [t, d] of Object.entries(C)) ck('f. "' + t + '" -> ' + (d || 'a question'), (M.voiceCommand(t).do || '') === d, M.voiceCommand(t));
{ const said = [], s = mk({ had: false, ready: false }), synth = phoneSynth(said), asked = [], win = { addEventListener() {}, removeEventListener() {}, dispatchEvent() {}, localStorage: mem() };
  const talker = E.createTalker({ synth, studio: s, win, gapMs: 0, waitMs: 60 });
  const c = M.createConversation({ win, nav: {}, doc: null, talker, createMic: E.createMic, noMic: true, SpeechRecognition: null, storage: mem(), quietMs: 1e5, answer: async (t) => { asked.push(t); if (/slow/.test(t)) await wait(120); return 'You have $599 of room. The CPI is on Jan 13.'; } });
  const words = () => said.map((u) => u.text).join(' ').trim(), idle = async () => { for (let i = 0; i < 100 && talker.busy(); i++) await wait(5); await wait(5); };
  c.submit('how much room'); await wait(5); await idle(); ck('f. he answers', /five hundred and ninety-nine dollars of room.*January the thirteenth/.test(words()), words());
  said.length = 0; c.submit('a slow question'); await wait(140); await idle(); ck('f. long thinking: one short "One moment." and then the answer', /^One moment\. You have/.test(words()), words());
  // spoken commands go through the same door as his words
  const R = []; class SR { start() { R.push(this); } stop() {} abort() {} }
  const s2 = mk({ had: false, ready: false }), t2 = E.createTalker({ synth, studio: s2, win, gapMs: 0, waitMs: 0 }), q2 = [];
  const c2 = M.createConversation({ win, nav: {}, doc: null, talker: t2, createMic: E.createMic, noMic: true, SpeechRecognition: SR, storage: mem(), quietMs: 1e5, answer: async (t) => { q2.push(t); return 'The first sentence is here. The second sentence is here. The third sentence is here.'; } });
  const hear = (t) => { const r = R[R.length - 1], x = [{ transcript: t }]; x.isFinal = true; r.onresult({ results: [x] }); }, quiet = async () => { await wait(5); for (let i = 0; i < 100 && t2.busy(); i++) await wait(5); await wait(5); };
  await c2.start(); hear('tell me'); await quiet(); said.length = 0; hear('say that again'); await quiet();
  ck('f. "say that again": the same words, no brain asked', q2.length === 1 && /first sentence.*third sentence/.test(words()), [q2, words()]);
  said.length = 0; hear('slower'); await quiet(); ck('f. "slower" is kept and confirmed', s2.get().speed === 0.88 && words() === 'Slower it is.', [s2.get().speed, words()]);
  said.length = 0; hear('use Michael'); await quiet(); ck('f. another voice', s2.get().person === 'michael' && said[0].voice.name === 'Evan (Enhanced)', s2.get());
  hear('whisper'); await quiet(); ck('f. whisper', s2.quiet() === 'whisper');
  hear('normal voice'); await quiet(); ck('f. back to normal', s2.quiet() === '');
  said.length = 0; hear('tell me again please about it'); for (let i = 0; i < 200 && said.length < 2; i++) await wait(1); c2.tap(); await wait(5); said.length = 0; hear('go on'); await quiet();
  ck('f. cut in, then "go on": from the sentence he was in, to the end', /^The (second|third) sentence.*third sentence is here\.$/.test(words()) && q2.length === 2, [q2, words()]); }
ck('f. sounds: open, heard, bye; silent while he judges the mic', Snd.nextSound('', 'starting') === 'open' && Snd.nextSound('hearing', 'thinking') === 'heard' && Snd.nextSound('speaking', 'off', 'bye') === 'bye' && !Snd.nextSound('speaking', 'listening') && !Snd.nextSound('listening', 'hearing'));
console.log(`j-voice: ${ok} passed, ${bad} failed`); process.exit(bad ? 1 : 0);
