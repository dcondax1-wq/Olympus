// JARVIS's voice in the Claude app (tools/jarvis_deep/face/voice.js). No browser, no network, no real time: everything is a mock on a virtual clock.
//   node tests/test_p0101_appface_voice.mjs
import { createVoice, speakable, splitSentences, resumeAt, echoOf, hushOnly, rankVoices, DEFAULT_VOICE } from '../tools/jarvis_deep/face/voice.js';
let bad = 0; const ok = (name, c, why = '') => { if (!c) bad++; console.log((c ? '[PASS] ' : '[FAIL] ') + name + (c ? '' : '  ' + JSON.stringify(why))); };
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const CHROME = 'Mozilla/5.0 (Macintosh) Chrome/140 Safari/537.36', DESK = 'Mozilla/5.0 (Macintosh) Claude/1.9 Chrome/140 Electron/38 Safari/537.36', IAPP = 'Mozilla/5.0 (iPhone; CPU iPhone OS 19_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148', ISAF = IAPP + ' Version/19.0 Safari/604.1';

/* ---------------- a small world with its own clock */
function world({ ua = CHROME, speech = false, tts = true, dict = false, synth = null, store = {}, ttsFail = null, field = true, recFail = null, slowTts = 0 } = {}) {
  const w = { t: 1000, q: new Map(), id: 0, log: [], states: [], asked: [], heard: [], notes: [], levels: [], said: [], sending: [], recs: [], starts: 0, dstarts: 0, spoken: [], calls: [], uttered: [], fired: 0 };
  const win = w.win = { navigator: { userAgent: ua, maxTouchPoints: 0 }, console, setTimeout: (f, ms = 0) => { const i = ++w.id; w.q.set(i, { at: w.t + Math.max(0, ms), f }); return i; }, clearTimeout: (i) => w.q.delete(i) };
  const micro = async () => { for (let i = 0; i < 12; i++) await null; };
  w.run = async (ms) => { const end = w.t + ms; await micro(); for (;;) { let best = null; for (const [i, x] of w.q) if (x.at <= end && (!best || x.at < best[1].at || (x.at === best[1].at && i < best[0]))) best = [i, x]; if (!best) break; w.q.delete(best[0]); w.t = Math.max(w.t, best[1].at); w.fired++; best[1].f(); await micro(); } w.t = end; await micro(); };
  if (speech) win.webkitSpeechRecognition = class {
    constructor() { w.recs.push(this); this.R = []; }
    start() { w.starts++; w.inTap && (w.syncStart = true); if (recFail) { const e = recFail; win.setTimeout(() => { this.onerror && this.onerror({ error: e }); this.onend && this.onend(); }, 20); return; } this.on = true; win.setTimeout(() => this.onstart && this.onstart({}), 5); }
    stop() { this.abort(); } abort() { if (!this.on) return; this.on = false; win.setTimeout(() => this.onend && this.onend({}), 10); }
    hear(text, fin = false, same1 = true) { const last = this.R[this.R.length - 1], r = Object.assign([{ transcript: text }], { isFinal: fin }); if (last && !last.isFinal && same1) this.R[this.R.length - 1] = r; else this.R.push(r); this.onresult({ results: this.R, resultIndex: this.R.length - 1 }); }
  };
  w.rec = () => w.recs[w.recs.length - 1]; w.micOn = () => w.recs.some((r) => r.on);
  /* Claude's voice: 60 ms a letter, one line after another */
  const L = { state: [], line: [], pos: [], sound: [] }, T = { playing: null, lines: [], n: 0 }, fire = (k, e) => L[k].forEach((f) => f(e)), sub = (k) => (f) => { L[k].push(f); return () => { L[k] = L[k].filter((x) => x !== f); }; };
  const play = () => { const l = T.lines.shift(); if (!l) { T.playing = null; fire('state', { state: 'idle', reason: 'completed' }); return; } T.playing = l; l.ms = 0; w.spoken.push(l.text); fire('line', { line: T.n++, id: l.id }); const step = () => { if (T.playing !== l) return; l.ms += 100; fire('pos', { ms: l.ms, line: 0, id: l.id }); if (l.ms >= l.text.length * 60) { if (!--l.job.left) l.job.yes({ playedMs: 1 }); play(); } else win.setTimeout(step, 100); }; win.setTimeout(step, 100); };
  const end = (reason) => { const all = [T.playing, ...T.lines].filter(Boolean); T.playing = null; T.lines = []; for (const j of new Set(all.map((l) => l.job))) j.no({ code: reason === 'stopped' || reason === 'interrupted' ? 'stopped' : reason, reason }); if (all.length) fire('state', { state: 'idle', reason }); };
  w.ttsEnd = end; w.ttsBusy = () => !!T.playing;
  const give = (kind) => (x, o) => new Promise((yes, no) => { w.calls.push({ kind, x, o }); if (w.dictOn) { no({ code: 'busy' }); return; } if (w.ttsFail || ttsFail) { no({ code: w.ttsFail || ttsFail }); return; } const A = (typeof x === 'string' ? [{ text: x }] : x), job = { left: A.length, yes, no }; if (kind === 'speak') end('stopped'); const idle = !T.playing; T.lines.push(...A.map((l) => ({ ...l, job }))); if (idle) { fire('state', { state: 'speaking' }); play(); } });
  const ttsNs = { speak: give('speak'), add: give('add'), stop: async () => { w.ttsStops = (w.ttsStops || 0) + 1; end('stopped'); }, onState: sub('state'), onLine: sub('line'), onPosition: sub('pos'), setRate: async (r) => { w.rate = r; }, soundButton: async () => !!w.soundButton, onSound: sub('sound') };
  w.sound = (v) => fire('sound', { drawn: true, on: v });
  /* Claude's dictation */
  const DL = { state: [], part: [], fin: [] }, dsub = (k) => (f) => { DL[k].push(f); return () => { DL[k] = DL[k].filter((x) => x !== f); }; }, dfire = (k, e) => DL[k].forEach((f) => f(e));
  const dNs = { start: () => { w.dstarts++; if (!w.inTap) w.badStart = true; w.dictOn = true; end('interrupted'); dfire('state', { state: 'listening' }); return Promise.resolve(); }, stop: () => { w.dstops = (w.dstops || 0) + 1; return new Promise((y) => win.setTimeout(() => { if (w.lastWord) dfire('fin', { text: w.lastWord }); w.dictOn = false; dfire('state', { state: 'idle', reason: 'stopped' }); y(); }, 80)); }, onPartial: dsub('part'), onFinal: dsub('fin'), onState: dsub('state') };
  w.partial = (text) => dfire('part', { text }); w.final = (text) => dfire('fin', { text });
  if (synth) { win.SpeechSynthesisUtterance = class { constructor(t) { this.text = t; } }; let cur = null; win.speechSynthesis = { getVoices: () => synth, speak(u) { if (!u.text) { w.primed = true; return; } cur = u; w.uttered.push(u.text); u.onstart && u.onstart({}); win.setTimeout(() => { if (cur === u) { cur = null; u.onend && u.onend({}); } }, u.text.length * 60); }, cancel() { const u = cur; cur = null; if (u && u.onerror) u.onerror({ error: 'canceled' }); } }; }
  const FL = {}; w.field = field ? { value: '', focus() { w.focused = (w.focused || 0) + 1; }, addEventListener: (k, f) => { (FL[k] = FL[k] || []).push(f); }, removeEventListener: (k, f) => { FL[k] = FL[k].filter((x) => x !== f); } } : null; w.FL = FL;
  const emit = (k, e) => (FL[k] || []).forEach((f) => f(e));
  w.type = (s) => { for (const c of s) { emit('keydown', { key: c }); emit('beforeinput', { inputType: 'insertText', data: c }); w.field.value += c; emit('input', { inputType: 'insertText', data: c }); } };
  w.put = (v, inputType = 'insertText', data = null) => { emit('beforeinput', { inputType, data }); w.field.value = v; emit('input', { inputType, data }); };
  w.store = { ...store };
  w.v = createVoice({ win, field: w.field, now: () => w.t, store: { get: (k) => w.store[k], set: (k, v) => { w.store[k] = v; } },
    use: (n) => (n === 'tts' ? new Promise((y) => win.setTimeout(() => y(tts ? ttsNs : null), slowTts)) : Promise.resolve(n === 'dictation' && dict ? dNs : null)),
    onState: (s) => w.states.push(s), onHeard: (t, f) => w.heard.push([t, f]), onAsk: (t) => w.asked.push(t), onLevel: (x) => w.levels.push(x), onNote: (t) => w.notes.push(t), onCaps: (c) => { w.caps = c; }, onSending: (x) => w.sending.push(x), onSaid: (i, t) => w.said.push([i, t]) });
  w.tap = () => { w.inTap = true; w.syncStart = false; w.v.tap(); w.inTap = false; };
  return w;
}
const A3 = 'Good morning, sir. Your balance is $1,250.50 today, up 4.5%. The plan for the afternoon is to keep everything quiet and safe.';

/* ---------------- words */
ok('sentences do not break on e.g., U.S., 3.5, Mr., J.A.R.V.I.S., $1,250.50', same(speakable('Mr. Powell of the U.S. Treasury paid $1,250.50, e.g. 3.5 percent. J.A.R.V.I.S. agrees. The end.'), ['Mr. Powell of the U.S. Treasury paid $1,250.50, e.g. 3.5 percent.', 'J.A.R.V.I.S. agrees.', 'The end.']), speakable('Mr. Powell of the U.S. Treasury paid $1,250.50, e.g. 3.5 percent. J.A.R.V.I.S. agrees. The end.'));
ok('an answer that is still growing keeps its open end back', same(splitSentences('It is 3.', false).done, []) && same(speakable('All good. It went up 3.', false), ['All good.']) && same(speakable('Met Mr. ', false), []));
{ const S = speakable('## Your day:\n**Room:** $400 left [1]\n- See [the page](https://a.b/c). https://x.y/z.\n```js\na.b. C\n```\n| a | b |\n|--|--|\n| 1 | 2 |\n\nDone \u{1F389} now \u2014 finally'); ok('markup, code, tables, links, citations and emojis are not read', same(S, ['Your day.', 'Room: $400 left.', 'See the page.', 'The code is on your screen.', 'The table is on your screen.', 'Done now, finally.']), S); }
{ let steady = true; const t = 'Yes. No. 5 is the one, e.g. the **bold** one at 9:30 a.m. The U.S. market opens. See [it here](https://a.b/c.d). Fine!\n- One thing\n- Two: things\n\n```\nx. Y\n```\nIt ends. Here', full = speakable(t); for (let i = 1; i <= t.length; i++) { const p = speakable(t.slice(0, i), false); if (!same(p, full.slice(0, p.length))) steady = [t.slice(0, i), p]; } ok('letter by letter, a sentence once given never changes', steady === true, steady); }
ok('a rewritten text goes on after what was spoken', resumeAt(['A one is here.', 'You have $5 left now.'], ['A one is here.', 'You have $7 left now.', 'Next.']) === 2 && resumeAt(['The table is on your screen.'], ['The table is on your screen.', 'B is good.', 'The table is on your screen.']) === 1);
ok('echo: his own words in order, numbers said as words', echoOf('your balance is twelve fifty', 'Sir, your balance is $1,250 today').all && !echoOf('what is the news today', 'Your balance is fine. The plan is to wait for what comes today and then the news').all);
ok('order to be still or a question', ['stop', 'quiet', 'jarvis stop', 'hold on'].every(hushOnly) && !['no', 'yes', 'stop loss at 20', 'what now'].some(hushOnly));
ok('British men first', same(rankVoices([{ name: 'Samantha', lang: 'en-US' }, { name: 'Kate', lang: 'en-GB' }, { name: 'Daniel', lang: 'en-GB' }, { name: 'Anna', lang: 'de-DE' }, { name: 'Google UK English Male', lang: 'en-GB' }, { name: 'Microsoft Ryan Online (Natural)', lang: 'en-GB' }]).map((v) => v.name), ['Microsoft Ryan Online (Natural)', 'Google UK English Male', 'Daniel', 'Kate', 'Samantha']));

/* ---------------- speaking while the text streams */
{
  const w = world(); await w.run(10); w.v.begin(); w.v.words('Good morning, sir. Your bal'); await w.run(50);
  ok('the first sentence is spoken while the answer still streams', same(w.spoken, ['Good morning, sir.']) && w.v.state === 'speaking', w.spoken);
  ok('Claude speaks with the default voice in British English', w.calls[0].kind === 'speak' && w.calls[0].o.voice === DEFAULT_VOICE && w.calls[0].o.language === 'en-GB', w.calls[0]);
  for (let i = 30; i < A3.length; i += 9) { w.v.words(A3.slice(0, i)); await w.run(30); } w.v.end({ text: A3 }); await w.run(12000);
  ok('everything is spoken once and in order', w.spoken.join(' ') === A3, w.spoken); ok('few starts: one speak, the rest added', w.calls.filter((c) => c.kind === 'speak').length === 1 && w.calls.length <= 3, w.calls.map((c) => c.kind));
  ok('onSaid names each sentence', same(w.said.map((x) => x[0]), [0, 1, 2]) && w.said[1][1] === 'Your balance is $1,250.50 today, up 4.5%.', w.said);
  ok('level moves like speech and ends at 0', Math.max(...w.levels) > 0.4 && w.levels[w.levels.length - 1] === 0 && w.levels.every((x) => x >= 0 && x <= 1) && new Set(w.levels.map((x) => x.toFixed(2))).size > 15);
  ok('back to idle, and no timer keeps running', w.v.state === 'idle' && w.q.size === 0, [w.v.state, w.q.size]);
}
{
  const w = world(); await w.run(10); w.v.begin(); w.v.words('You have $1,250 left. The day is'); await w.run(300); w.v.words('You have $1,200 left. The day is calm. All'); await w.run(200); w.v.end({ text: 'You have $1,200 left. The day is calm. All is well.' }); await w.run(9000);
  ok('a corrected number is not said twice and nothing stutters', w.spoken.join(' ') === 'You have $1,250 left. The day is calm. All is well.', w.spoken);
}
{ const w = world(); await w.run(10); w.v.begin(); w.v.words('Working on'); w.v.end({ text: 'A very long text. With more.', say: 'Short version, sir.' }); await w.run(3000); ok('the short version replaces the text when nothing was spoken', same(w.spoken, ['Short version, sir.']), w.spoken); }
{
  const w = world(), long = Array.from({ length: 60 }, (_, i) => `This is sentence number ${i + 1} of a rather long answer for him.`).join(' '); await w.run(10); w.v.begin(); for (let i = 200; i < long.length; i += 200) { w.v.words(long.slice(0, i)); await w.run(20); } w.v.end({ text: long }); await w.run(200000);
  const t = w.spoken.join(' '); ok('about 90 seconds, then "The rest is on your screen." once', t.length > 1250 && t.length < 1450 && t.endsWith('The rest is on your screen.') && t.split('The rest is').length === 2 && /him\. The rest/.test(t), t.slice(-90));
}
{ const w = world(); await w.run(10); w.v.say(A3); await w.run(600); w.v.hush(); await w.run(5000); ok('hush is silent at once', w.v.state === 'idle' && w.spoken.length === 1 && !w.ttsBusy(), w.spoken); }
{ const w = world(); await w.run(10); w.v.begin(); w.v.words('One is done. Two'); await w.run(100); w.v.hush(); w.v.words('One is done. Two is done. Three'); w.v.end('One is done. Two is done. Three is done.'); await w.run(5000); ok('a hushed answer stays silent while it streams on', w.spoken.length === 1, w.spoken); w.v.on(false); w.v.say('Hello there.'); await w.run(500); ok('voice switch off: nothing is spoken', w.spoken.length === 1 && w.store['jdeep.voice'] === '0'); }

/* ---------------- hands-free with the browser's recogniser */
{
  const w = world({ speech: true, dict: true }); await w.run(10); ok('Chrome tab: speech, Claude, hands-free', same(w.v.caps, { talk: 'speech', say: 'claude', handsFree: true, soundButton: false }), w.v.caps);
  w.tap(); ok('tap starts the recogniser inside the tap', w.syncStart && w.v.state === 'listening'); await w.run(200);
  w.rec().hear('what is'); await w.run(300); w.rec().hear('what is my balance', true); await w.run(1200); ok('not asked before the silence is over', w.asked.length === 0); await w.run(300); ok('asked once, by silence', same(w.asked, ['what is my balance']), w.asked);
  w.v.begin(); w.v.words('Good morning, sir. Your'); await w.run(200); w.v.words(A3); w.v.end({ text: A3 }); await w.run(300);
  w.rec().hear('good morning sir'); await w.run(900); w.rec().hear('good morning sir your balance is twelve fifty'); await w.run(200); w.rec().hear('good morning sir your balance is twelve fifty point five today', true); await w.run(400);
  ok('the echo of his own voice is ignored', w.v.state === 'speaking' && w.asked.length === 1 && w.ttsBusy(), [w.v.state, w.heard.slice(-2)]);
  w.rec().hear('what about the news'); await w.run(60); ok('he cuts in by talking', w.v.state === 'listening' && !w.ttsBusy(), w.v.state);
  w.rec().hear('what about the news and'); await w.run(1700); ok('an open "and" gets more time', w.asked.length === 1); w.rec().hear('what about the news and oil', true); await w.run(1400); ok('what he said while cutting in is asked', w.asked[1] === 'what about the news and oil', w.asked);
  const st = w.starts, sp = w.spoken.length; w.v.begin(); w.v.words('Oil is up. Gold'); w.v.end('Oil is up. Gold is flat.'); await w.run(3200);
  ok('after the answer it listens again by itself', w.v.state === 'listening' && w.micOn() && w.spoken.length > sp && w.dstarts === 0, [w.v.state, w.starts - st]);
  w.v.say(A3); await w.run(500); w.rec().hear('stop'); await w.run(40); ok('"stop" hushes at once', !w.ttsBusy() && w.v.state === 'listening'); await w.run(2000); ok('"stop" alone is not asked', w.asked.length === 2, w.asked);
  await w.run(26000); ok('25 quiet seconds: idle, the ear is closed', w.v.state === 'idle' && !w.micOn(), w.v.state); ok('idle costs nothing', w.q.size === 0, w.q.size);
}
{
  const w = world({ speech: true, recFail: 'network' }); await w.run(10); w.tap(); await w.run(24000);
  ok('a microphone that keeps failing is given up with one line', w.starts < 10 && w.notes.length === 1 && w.v.state === 'idle' && !w.q.size, [w.starts, w.notes, w.v.state]);
}
{
  const w = world({ speech: true, store: { 'jdeep.wake': '1' } }); await w.run(10); w.tap(); await w.run(25500); ok('with the wake word on, the ear stays open and the state is idle', w.v.state === 'idle' && w.micOn());
  w.rec().hear('some people talk here', true); await w.run(3000); ok('other talk is ignored', w.asked.length === 0 && w.v.state === 'idle'); w.rec().hear('hey Jarvis how is my day', true); await w.run(1500); ok('"hey JARVIS" and a question', same(w.asked, ['how is my day']), w.asked);
}
{
  const w = world({ speech: true }); await w.run(10); w.tap(); await w.run(50); w.rec().hear('how is oil'); await w.run(1400); ok('a result the browser never closes is asked once', same(w.asked, ['how is oil'])); const n = w.recs.length; await w.run(600); ok('and the recogniser starts anew', w.recs.length === n + 1 && w.micOn()); w.v.begin(); w.v.end('Oil is fine.'); await w.run(1500); w.rec().hear('and gold please', true); await w.run(1500); ok('the next turn has only the new words', w.asked[1] === 'and gold please', w.asked);
}
{
  const w = world({ speech: true }); await w.run(10); w.v.say(A3); await w.run(800); w.tap(); ok('tap while speaking: silent and listening, start() inside the tap', w.syncStart && !w.ttsBusy() && w.v.state === 'listening', [w.syncStart, w.v.state]); w.tap(); await w.run(50); ok('a second tap with nothing said stops', w.v.state === 'idle' && !w.micOn());
  w.tap(); await w.run(50); w.rec().hear('show my'); await w.run(100); w.tap(); w.rec().hear('show my day'); await w.run(320); ok('tap ends the turn and asks, with the word that was still on its way', same(w.asked, ['show my day']), w.asked); w.v.hush(); ok('hush with the ear open says listening', w.v.state === 'listening'); w.v.stop(); await w.run(50); ok('KILL: silent and deaf', w.v.state === 'idle' && !w.micOn()); w.v.say('Still here.'); await w.run(4000); ok('after KILL it does not listen by itself', !w.micOn() && w.v.state === 'idle');
}
{
  const w = world({ speech: true, dict: true, recFail: 'not-allowed' }); await w.run(10); w.tap(); await w.run(100); ok('not-allowed falls back to dictation', w.v.caps.talk === 'dictation' && !w.v.caps.handsFree && w.v.state === 'idle' && w.dstarts === 0, [w.v.caps, w.v.state]); w.tap(); await w.run(50); ok('and the next tap dictates', w.dstarts === 1 && w.starts === 1 && w.v.state === 'listening');
}

{
  const w = world({ speech: true }); await w.run(10); w.v.on(false); w.tap(); await w.run(50); w.rec().hear('how is oil', true); await w.run(1400); w.v.begin(); w.v.words('Oil is up. So'); w.v.end('Oil is up. So is gas.'); await w.run(50); ok('voice off: it listens again right after the answer', w.v.state === 'listening' && !w.spoken.length, w.v.state);
  w.rec().hear('and gold now', true); await w.run(1400); w.rec().hear('stop', true); await w.run(1400); w.v.end({ text: '', error: { code: 'cancelled', text: 'Stopped.' } }); await w.run(50); ok('a cancelled answer leads back to listening', w.v.state === 'listening' && w.asked.length === 2, [w.v.state, w.asked]);
  w.v.on(true); w.v.begin(); w.v.words('Gold is flat. It'); w.v.end('Gold is flat. It is calm.'); await w.run(200); w.v.words('Gold is flat. It is calm.'); await w.run(4000); ok('late words of a finished answer are not said again', w.spoken.join(' ') === 'Gold is flat. It is calm.', w.spoken);
  w.v.handsFree(false); w.tap(); await w.run(30); w.tap(); await w.run(30); w.rec().hear('what now then', true); await w.run(1400); w.v.say('Nothing to do.'); await w.run(3000); ok('hands-free off: the microphone is closed after the turn', !w.micOn() && w.v.state === 'idle' && w.asked.length === 3, [w.micOn(), w.v.state, w.asked]);
}
{
  const w = world({ speech: true, store: { 'jdeep.wake': '1', 'jdeep.hands': '0' } }); await w.run(10); w.tap(); await w.run(25500); w.rec().hear('bla bla hey Jarvis'); await w.run(1500); w.rec().hear('bla bla hey Jarvis show my day'); await w.run(1500); ok('"hey JARVIS", a pause, then the question', same(w.asked, ['show my day']), w.asked); w.v.say('Here it is, sir.'); await w.run(2500); ok('with the wake word the ear stays open afterwards, state idle', w.micOn() && w.v.state === 'idle');
}
{
  const w = world({ speech: true }), talk = 'The stop is at twenty one thousand, sir. We wait for the sweep and then we look at the close of the candle before anything else happens.'; await w.run(10); w.tap(); await w.run(50); w.v.say(talk); await w.run(1500); w.rec().hear('stop'); await w.run(400); ok('the word "stop" said by JARVIS himself does not stop him', w.ttsBusy());
  let cut = 0; const W2 = talk.toLowerCase().replace(/[.,]/g, '').split(' '); for (let i = 2; i < W2.length; i++) { w.rec().hear(W2.slice(0, i).map((x, k) => (k % 5 === 4 ? x + 'o' : x)).join(' ')); await w.run(200); if (!w.ttsBusy() && i < 20) cut++; } ok('badly heard echo does not cut him off', cut === 0, cut);
  w.v.say(talk); await w.run(3000); w.rec().hear('the stop is at twenty one thousand sir what about my account balance', false, false); await w.run(50); ok('his words after an echo in the same breath cut in', !w.ttsBusy() && w.v.state === 'listening'); await w.run(1500); ok('and only his words are asked', same(w.asked, ['what about my account balance']), w.asked);
}

/* ---------------- Claude's dictation (desktop app) */
{
  const w = world({ ua: DESK, speech: true, dict: true }); await w.run(10); ok('desktop app: dictation, one tap per turn', same(w.v.caps, { talk: 'dictation', say: 'claude', handsFree: false, soundButton: false }), w.v.caps);
  w.v.say(A3); await w.run(500); w.tap(); ok('tap while speaking hushes and listens, start() inside the tap', w.dstarts === 1 && !w.badStart && !w.ttsBusy() && w.v.state === 'listening', [w.dstarts, w.v.state]);
  await w.run(300); w.partial('how is'); await w.run(500); w.final('How is'); w.partial(''); w.partial(' my day'); w.lastWord = ' my day?'; await w.run(1500); ok('dictation ends by silence and asks once, with the last words', same(w.asked, ['How is my day?']) && w.dstops === 1, [w.asked, w.dstops]);
  w.v.begin(); w.v.words('Fine. All'); w.v.end('Fine. All is well.'); await w.run(4000); ok('after the answer it does not start dictation by itself', w.dstarts === 1 && w.v.state === 'idle' && w.spoken.slice(-1)[0].endsWith('well.'), [w.dstarts, w.spoken]);
  w.lastWord = ''; w.tap(); await w.run(50); w.final('stop'); await w.run(1500); ok('"stop" dictated is not asked', w.asked.length === 1 && w.v.state === 'idle'); w.tap(); await w.run(15000); ok('dictation without a word closes by itself', w.v.state === 'idle' && !w.dictOn && w.asked.length === 1);
}

/* ---------------- when Claude's voice says no */
const DEV = [{ name: 'Samantha', lang: 'en-US', voiceURI: 's' }, { name: 'Daniel', lang: 'en-GB', voiceURI: 'd' }];
{ const w = world({ synth: DEV, ttsFail: 'not_granted' }); await w.run(10); w.v.say(A3); await w.run(3000); ok('switched off by him: no other voice speaks', w.uttered.length === 0 && w.v.caps.say === null && w.v.state === 'idle' && w.v.choices().length === 0 && w.notes.length === 1, [w.uttered, w.v.caps, w.notes]); w.v.say('Again.'); await w.run(500); ok('and it is not tried again', w.calls.length === 1, w.calls.length); }
{ const w = world({ synth: DEV, tts: false }); await w.run(10); ok('no Claude voice: the device speaks, a British man first', w.v.caps.say === 'device' && w.v.chosen === 'device:d', [w.v.caps, w.v.chosen]); w.v.prime(); w.v.say(A3); await w.run(12000); ok('one utterance per sentence', w.primed && same(w.uttered, speakable(A3)) && w.v.state === 'idle', w.uttered); w.v.say(A3); await w.run(300); w.v.hush(); await w.run(3000); ok('hush works there too', w.uttered.length === 4 && w.v.state === 'idle', w.uttered.length); }
{ const w = world({ synth: DEV, ttsFail: 'unavailable' }); await w.run(10); w.v.say('One here. Two here.'); await w.run(4000); ok('unavailable: the device voice takes over from the start', w.uttered.join(' ') === 'One here. Two here.' && w.v.caps.say === 'device', w.uttered); }
{ const w = world(); await w.run(10); w.v.say(A3); await w.run(500); w.ttsEnd('rate_limited'); await w.run(100); ok('rate limit in the middle: one plain line, text stays', w.notes.length === 1 && w.v.state === 'idle' && !/[!\u2014]/.test(w.notes[0]), w.notes); const n = w.calls.length; w.v.say('More.'); await w.run(200); ok('and it waits before it tries again', w.calls.length === n); }
{ const w = world({ ttsFail: 'no_gesture' }); await w.run(10); w.v.say('Hello, sir.'); await w.run(100); ok('no tap yet: it says what to do', w.notes.length === 1 && w.v.state === 'idle'); w.ttsFail = ''; const f = world(); await f.run(10); f.ttsFail = 'no_gesture'; f.v.say('Hello, sir.'); await f.run(100); f.ttsFail = ''; f.v.prime(); await f.run(50); ok('the next press speaks it', same(f.spoken, ['Hello, sir.']), f.spoken); }
{ const w = world({ ua: ISAF }); w.soundButton = true; await w.run(10); ok('Safari: a place for the platform sound button is asked for', w.caps.soundButton); w.v.attach({}); await w.run(10); w.sound(false); w.v.say('Hello, sir.'); await w.run(100); ok('platform sound button: waits for it with one line', w.v.caps.soundButton && w.calls.length === 0 && w.notes.length === 1, [w.v.caps, w.notes]); w.sound(true); await w.run(100); ok('and speaks when he turns it on', same(w.spoken, ['Hello, sir.'])); }
{ const w = world({ slowTts: 5000 }); await w.run(10); w.v.begin(); w.v.words('First one. Sec'); await w.run(300); ok('the voice is not there yet: nothing is lost', w.v.caps.say === null && w.v.state === 'idle'); w.v.end('First one. Second one.'); await w.run(8000); ok('it speaks when the platform answers', w.spoken.join(' ') === 'First one. Second one.', w.spoken); }
{ const w = world({ synth: DEV }); await w.run(10); const C = w.v.choices(); ok('choices: four Claude voices and good device voices', C.length === 6 && C[0].id === 'claude:buttery' && C[4].id === 'device:d' && w.v.chosen === 'claude:buttery', C); w.v.choose('device:d'); w.v.say('Hi there.'); await w.run(900); ok('his choice is used', same(w.uttered, ['Hi there.']) && w.calls.length === 0); w.v.choose('claude:rounded'); w.v.rate(9); w.v.say('Hi there.'); await w.run(900); ok('voice and pace are kept', w.calls[0].o.voice === 'rounded' && w.calls[0].o.rate === 1.4 && w.store['jdeep.rate'] === '1.4', w.calls); }

/* ---------------- iPhone app: the keyboard's microphone */
{
  const w = world({ ua: IAPP, speech: true, tts: false }); await w.run(10); ok('iPhone app: keyboard only', same(w.v.caps, { talk: 'keyboard', say: null, handsFree: false, soundButton: false }), w.v.caps); w.tap(); ok('tap focuses the field', w.focused === 1);
  w.put('How'); await w.run(200); w.put('How is my'); await w.run(200); w.put('How is my day'); await w.run(1000); ok('dictated words: the ring fills', w.sending.some((x) => x > 0.3 && x < 1) && w.asked.length === 0 && w.v.state === 'listening', w.sending.slice(-3)); await w.run(1100); ok('dictated words send themselves', same(w.asked, ['How is my day']) && w.v.state === 'idle', w.asked);
  w.field.value = ''; w.type('how is my whole day going'); await w.run(5000); ok('typed text is never sent by itself', w.asked.length === 1);
  w.put('how is my whole day going today', 'insertReplacementText'); await w.run(4000); ok('autocorrect does not count', w.asked.length === 1);
  w.field.value = ''; for (const s of ['I ', 'I am ', 'I am fine ', 'I am fine now ']) { w.put(s); await w.run(400); } await w.run(4000); ok('the suggestion bar does not count', w.asked.length === 1, w.asked);
  w.field.value = ''; w.put('Show me my accounts'); await w.run(600); w.type('x'); await w.run(4000); ok('a typed key cancels it', w.asked.length === 1 && w.sending[w.sending.length - 1] === 0, w.sending.slice(-2));
  w.field.value = ''; w.put('Look at this pasted text', 'insertFromPaste'); await w.run(4000); ok('pasted text is not sent', w.asked.length === 1);
  w.field.value = ''; w.v.autoSend(false); w.put('Show me my accounts'); await w.run(4000); ok('the setting switches it off', w.asked.length === 1 && w.store['jdeep.autosend'] === '0');
}

/* ---------------- the end */
for (const o of [{ speech: true }, { ua: DESK, dict: true }, { tts: false, synth: DEV }]) {
  const w = world(o); await w.run(10); w.tap(); await w.run(100); if (o.speech) w.rec().hear('what is this'); if (o.dict) w.partial('what is this'); w.v.destroy(); const n = [w.states.length, w.levels.length, w.asked.length, w.heard.length].join(); ok('nothing runs after destroy ' + JSON.stringify(Object.keys(o)), w.q.size <= 1 && !Object.values(w.FL).some((x) => x.length), w.q.size);
  w.v.tap(); w.v.say('Hello.'); w.v.words('Hello. You'); w.v.end('x'); await w.run(60000); ok('and it stays silent', [w.states.length, w.levels.length, w.asked.length, w.heard.length].join() === n && !w.spoken.length && !w.uttered.length && !w.micOn() && !w.q.size);
}
{ const w = world(); await w.run(10); w.v.say(A3); await w.run(500); w.v.destroy(); await w.run(5000); ok('destroy while speaking stops the voice', !w.ttsBusy() && w.spoken.length === 1); }
console.log(bad ? `${bad} failed` : 'all good'); process.exit(bad ? 1 : 0);
