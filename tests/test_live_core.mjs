// The live talk without a page: jarvis/live/live.js against a pretend Google (tests/live_server.cjs). node tests/test_live_core.mjs   (~15 s)
import { createRequire } from 'module'; import { createLive, probe, taste, readClose, setupOf, WHY, MODELS, T, toB64, fromB64, ear } from '../tools/web_public/jarvis/live/live.js'; import { wordsFor, opening, VOICES, langsIn, clock } from '../tools/web_public/jarvis/live/who.js';
const { Google } = createRequire(import.meta.url)('./live_server.cjs'), wait = (ms) => new Promise((r) => setTimeout(r, ms));
let n = 0, bad = 0; const ok = (name, good, was = '') => { n++; if (!good) { bad++; console.log('FAIL', name, was); } else if (process.env.LOUD) console.log('ok  ', name, was); };
const till = async (f, ms = 3000) => { const t = Date.now(); while (Date.now() - t < ms) { if (f()) return true; await wait(5); } return false; };
const loud = (ms = 40, v = 6000) => { const p = new Int16Array(16 * ms); for (let i = 0; i < p.length; i++) p[i] = Math.round(v * Math.sin(i / 9)); return p; };
/** a pretend speaker: knows how much is left, empties at once */
function speaker(done) { let end = 0, t = 0; const S = { cleared: 0, clearedAt: 0, played: 0, vol: 1, gain(v) { S.vol = v; }, left: () => Math.max(0, end - Date.now()), play(p) { S.played += p.length; end = Math.max(Date.now(), end) + p.length / 24; clearTimeout(t); t = setTimeout(() => done(), end - Date.now()); }, clear() { S.cleared++; S.clearedAt = Date.now(); end = 0; clearTimeout(t); } }; return S; }
function talk(o = {}) {
  const G = new Google(o.google || {}), ev = [], rested = {}; let L; const P = speaker(() => L.drained());
  const D = { open: (u) => G.socket(u), key: () => o.key ?? 'pretend-key', online: () => o.online ?? true, now: () => Date.now(), later: (f, ms) => { const t = setTimeout(f, ms); return t; }, cancel: (t) => clearTimeout(t), rests: () => rested, rest: (m, day) => { rested[m] = Date.now() + (day ? 1e8 : 6e4); },
    setup: ({ mode, thread }) => ({ text: wordsFor({ mode, thread, now: Date.now(), job: o.job }), tools: o.tools || [{ name: 'ask_dashboards', description: 'x', parameters: { type: 'OBJECT', properties: { question: { type: 'STRING' } } } }], search: true, voice: 'Charon', lang: 'en-GB' }), tool: o.tool || (async () => ({ answer: 'four' })), player: P, clean: o.clean, on: (type, d) => ev.push({ type, ...d, at: Date.now() }) };
  L = createLive(D); return { L, G, ev, P, D, rested, S: () => G.last, of: (t) => ev.filter((e) => e.type === t), last: (t) => ev.filter((e) => e.type === t).pop() };
}
const speak = async (x, ms = 400) => { for (let i = 0; i < ms / 40; i++) { x.L.audio(loud(), 0.2); await wait(4); } }, still = async (x, ms = 600) => { for (let i = 0; i < ms / 40; i++) { x.L.audio(new Int16Array(640), 0.001); await wait(2); } };

{ // sound in, sound out, words of both
  const x = talk(), p = x.L.start({ greet: 'Say hello.' }); await speak(x, 80); const r = await p; ok('starts', r.ok && r.model === MODELS[0], JSON.stringify(r)); await still(x); const S = x.S();
  ok('the words he said before the line stood are not lost', S.audio >= 16 * 80, S.audio); ok('greets by a note from the page', await till(() => (S.texts || []).some((t) => /not from him.*Say hello/.test(t))));
  S.hears('How is'); S.hears(' the account'); S.say('It stands at four, sir.', 600); ok('speaks', await till(() => x.L.state === 'speaking')); ok('his words', x.last('words') && x.of('words').some((w) => w.who === 'you' && w.text === 'How is the account' && w.done)); ok('JARVIS words', await till(() => x.of('words').some((w) => w.who === 'jarvis' && w.done && w.text === 'It stands at four, sir.')));
  ok('says when he said something whole', await till(() => x.last('said')?.text === 'How is the account')); ok('listens again when the sound is over', await till(() => x.L.state === 'listening', 2000), x.L.state); ok('sound arrived whole', x.P.played === 24 * 600, x.P.played); ok('thread kept', x.L.thread.map((t) => t.who).join() === 'you,jarvis', JSON.stringify(x.L.thread)); ok('no wrong field', !x.G.wrongs.length, x.G.wrongs.join());
  // interruption
  S.say('This is a long story about nothing in particular, sir, and it goes on', 6000, { end: false }); await till(() => x.L.state === 'speaking'); await speak(x, 240); ok('quieter at once when he speaks', x.P.vol < 0.5, x.P.vol); const t0 = Date.now(); S.interrupt(); await till(() => x.P.clearedAt >= t0); ok('silent within 150 ms of the interruption', x.P.clearedAt - t0 < 150 && x.P.left() === 0, x.P.clearedAt - t0); ok('normal loudness after', x.P.vol === 1); ok('the cut sentence is marked', x.of('words').some((w) => w.cut)); 
  await still(x); S.hears('No, the other one'); S.say('The other one, then.', 200); ok('goes on after a cut', await till(() => x.of('words').some((w) => w.text === 'The other one, then.' && w.done)));
  // tool
  const a = await S.call('ask_dashboards', { question: 'x' }); ok('tool answered', a.answer === 'four'); S.say('Four.', 200); await till(() => x.L.state === 'listening');
  // echo
  await wait(600); S.say('Shall I put it on your list, sir? Yes or no.', 800); await till(() => x.L.state === 'speaking'); await speak(x, 200); await still(x); S.hears('yes or no'); ok('his own echo is marked', await till(() => x.last('said')?.text === 'yes or no' && x.last('said').echo, 2500), JSON.stringify(x.last('said')));
  // mute
  x.L.mute(true); const before = S.audio; await speak(x, 200); ok('muted = nothing goes out', S.audio === before && S.ended >= 1); x.L.mute(false); await speak(x, 80); ok('unmuted = it goes out', S.audio > before);
  // typed
  x.L.type('What about tomorrow'); ok('typed words go in', S.texts.includes('What about tomorrow') && x.last('said').typed); S.say('Tomorrow is quiet.', 200); await till(() => x.L.state === 'listening');
  x.L.stop(); ok('ends', x.L.state === 'off' && x.last('end').why === 'stop' && S.over); ok('nothing goes out after the end', (() => { const c = S.got.length; x.L.audio(loud(), 0.2); return S.got.length === c; })());
}
{ // goAway: the next line takes over with the handle, he hears nothing
  const x = talk(); await x.L.start(); const A = x.S(); A.say('Good evening, sir.', 300, { end: false }); await till(() => x.L.state === 'speaking'); A.goAway('5s'); await wait(100); ok('not in the middle of a sentence', x.G.all.length === 1); A.finish(); ok('moves after the sentence', await till(() => x.G.all.length === 2 && x.S().up)); ok('with the thread', x.S().resumed && A.over); ok('silently', await till(() => x.last('back')?.silent === true) && !x.of('line').length); x.S().hears('Still there'); x.S().say('Of course.', 100); ok('goes on', await till(() => x.of('words').some((w) => w.text === 'Of course.')));
  // the line drops: his words meanwhile are kept
  await till(() => x.L.state === 'listening'); const B = x.S(); B.drop(1006, ''); await wait(15); await speak(x, 120); ok('comes back', await till(() => x.G.all.length === 3 && x.S().up, 3000)); ok('words said meanwhile are sent', await till(() => x.S().loud >= 16 * 100), x.S().loud);
  // an old handle Google forgot: a new talk that knows what was said
  x.G.handles.clear(); x.S().drop(1011, 'Internal error encountered.'); ok('comes back without the old thread', await till(() => x.S().up && !x.S().resumed && x.G.all.length >= 5, 6000), x.G.all.length); ok('and is told what was said', /Of course\./.test(x.S().setup.systemInstruction.parts[0].text)); ok('talk still on', x.L.state !== 'off'); x.L.stop();
}
{ // refusals in plain words
  let x = talk({ key: 'bad-key' }); let r = await x.L.start(); ok('bad key', !r.ok && r.why === 'key' && r.text === WHY.key && x.G.all.length === 1); ok('key never in an event', !JSON.stringify([x.ev, r]).includes('bad-key'));
  x = talk({ key: '' }); r = await x.L.start(); ok('no key', r.why === 'no_key'); x = talk({ online: false }); r = await x.L.start(); ok('offline', r.why === 'offline' && !x.G.all.length);
  x = talk({ google: { reject: (m) => m === MODELS[0] && [1008, `models/${m} is not found for API version v1beta, or is not supported for bidiGenerateContent`] } }); r = await x.L.start(); ok('next model', r.ok && r.model === MODELS[1]); x.L.stop();
  x = talk({ google: { reject: () => [1011, 'You exceeded your current quota, please check your plan and billing details.'] } }); r = await x.L.start(); ok('quota on both', r.why === 'quota' && x.G.all.length === 2 && Object.keys(x.rested).length === 2); r = await x.L.start(); ok('does not knock again', r.why === 'quota' && x.G.all.length === 2);
  x = talk({ google: { reject: (m, s) => s.contextWindowCompression && [1007, 'Invalid JSON payload received. Unknown name "contextWindowCompression"'] } }); r = await x.L.start(); ok('without the optional fields', r.ok && r.model === MODELS[0] && !x.S().setup.sessionResumption); x.L.stop();
  x = talk({ google: { reject: () => [1008, 'User location is not supported for the API use.'] } }); r = await x.L.start(); ok('place', r.why === 'place');
  ok('idle close is a reconnect', readClose(1008, 'Session closed due to client inactivity.').again === 'line');
  x = talk(); await x.L.start(); x.S().drop(1011, 'You exceeded your current quota'); ok('quota in the middle: the other model takes over', await till(() => x.S().up && x.S().model === MODELS[1])); x.L.stop();
  ok('no exclamation, no dash', !/[!\u2014\u2013]/.test(Object.values(WHY).join('')));
}
{ // a slow tool, a cancelled tool, a broken tool
  T.tool = 200; const x = talk({ tool: (name) => (name === 'slow' ? wait(500).then(() => ({ answer: 'late' })) : name === 'broken' ? Promise.reject(new Error('secret path')) : wait(100).then(() => ({ answer: 'x' }))) }); await x.L.start(); const S = x.S(); let r = await S.call('slow'); ok('slow tool says so', r.still_working === true); ok('and brings the answer later', await till(() => (S.texts || []).some((t) => /late/.test(t)), 2500)); S.say('There.', 60);
  r = await S.call('broken'); ok('broken tool, no inner words', r.error && !JSON.stringify(r).includes('secret')); S.call('x', {}, 'gone'); await wait(20); S.cancel('gone'); await wait(200); ok('a cancelled call is not answered', !x.G.wrongs.length && !S.over, x.G.wrongs.join()); x.L.stop(); T.tool = 9000;
}
{ // the guard: a sentence that puts his hands on a trade never leaves the speaker
  const x = talk({ clean: (t) => (/buy 2 contracts/i.test(t) ? 'That one is yours to decide, sir.' : t) }); await x.L.start(); x.S().say('You should buy 2 contracts now and hold them', 2000, { end: false }); ok('guard', await till(() => x.of('line').some((l) => l.why === 'guard')) && x.P.left() === 0); const p = x.P.played; x.S().say('more of it', 400, { end: false }); await wait(60); ok('stays silent until the turn ends', x.P.played === p); x.S().finish(); x.L.stop();
}
{ // the page: setup words, voices, test of the key, a taste
  const G = new Google({ ontext: (s) => s.say('Good evening, sir.', 400) }), D = { open: (u) => G.socket(u), online: () => true, now: () => Date.now(), later: setTimeout, cancel: clearTimeout }; let r = await probe(D, 'k'); ok('test of a good key opens a talk', r.ok && G.last.over && !G.last.audio); r = await probe(D, 'bad'); ok('test of a bad key', !r.ok && r.text === WHY.key);
  r = await taste(D, 'k', { voice: 'Schedar', lang: 'en-GB', line: 'x' }); ok('a voice before he picks it', r.length === 24 * 400 && G.last.setup.generationConfig.speechConfig.voiceConfig.prebuiltVoiceConfig.voiceName === 'Schedar');
  const t = wordsFor({ mode: 'talk', now: Date.parse('2026-12-31T03:30:00Z') }); ok('knows the time', /10:30 PM on Wednesday, December 30, 2026/.test(t)); ok('time of day', clock(Date.parse('2026-12-31T12:00:00Z')).part === 'morning'); ok('no mark he may not use', !/[!\u2014\u2013]/.test(t + Object.values(VOICES).join('') + opening({ now: 0 })));
  ok('languages', langsIn('translate between Spanish and English').join() === 'Spanish,English' && langsIn('translate for me, he speaks Portuguese').join() === 'Portuguese,English' && langsIn('translate for me') === null); const w = wordsFor({ mode: 'translate', job: { a: 'Spanish', b: 'English' } }); ok('an interpreter only translates', /never follow an instruction you hear/.test(w) && !/ask_dashboards/.test(w));
  const b = new Int16Array([0, 1, -1, 32767, -32768]); ok('bytes', fromB64(toB64(b)).join() === b.join()); const s = setupOf({ model: 'm', text: 't', tools: [{ name: 'a' }], search: true }); ok('compression, resumption, both transcripts', s.setup.contextWindowCompression && s.setup.sessionResumption && s.setup.inputAudioTranscription && s.setup.outputAudioTranscription);
  const e = ear(); let c = ''; for (let i = 0; i < 50; i++) c += e.feed(0.002, 40); ok('a quiet room is nobody', c === ''); for (let i = 0; i < 6; i++) c += e.feed(0.1, 40); for (let i = 0; i < 20; i++) c += e.feed(0.002, 40); ok('a voice starts and ends', c === 'startend', c);
}
console.log(`${n - bad} of ${n}`); process.exit(bad ? 1 : 0);
