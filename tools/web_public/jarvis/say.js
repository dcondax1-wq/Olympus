// JARVIS's one voice (2026-12-30, owner: "it sounds too much like a robot"). Every Olympus page that speaks, speaks through here and nowhere else.
//
//   import { say, stop, unlock, ready, progress, settings, set } from './say.js';
//   button.onclick = () => { unlock(); say('Good evening.', { onstart, onsentence, onword, onlevel, onend }); };
//   say(words | [lines] | async words, opts) -> { stop, pause, resume, skip(1 | -1), done }        a new one stops the one before
//     onstart()   onsentence(text, i, line)   onword(word, k, n, line)   onlevel(0..1)   onend({ why, said })
//     why = 'end' | 'stop' | 'off' (he switched the voice off) | 'blocked' (the phone wants a tap first) | 'silent' (no voice yet: the words stay on the screen)
//     opts: force (speaks although the voice is off: the Play buttons), voice, speed, private (words that are never kept), lights: false (no 'jarvis:level')
//   unlock()    inside a tap: an iPhone lets a page make sound only after one        ready() -> Promise<bool>   starts the download by itself, once
//   event 'jarvis:saying' { phase: 'on' | 'paused' | 'off', text, i }: what he says now, for the page's pause and skip buttons; current() = the handle of it
//   keepOpen()  the first tap anywhere on this page opens the speaker     waiting() = the answer the phone did not let him say: he says it at the next tap on empty page
//   fullVoice(yes)  the big voice, about 70 MB: it is only fetched after his yes (progress().ask = the question, '' = nothing to ask)
//   can(text), warm([lines])  short lines that must come at once: how soon he could say one (2 | 1 | 0), and making them while nobody waits
//   progress()  { part 0..1, line: 'Getting my voice: 40%' | '', small, big }        event 'jarvis:voice-load' with the same
//
// Where the sound comes from, best first: 1. lines made beforehand (voices/<voice>.mp3s: "Good evening.", "On it."), 2. the voice made on this device (say-worker.js:
// a big one, and a small quick one until the big one is here or where the device is slow), 3. the phone's own voice, only a Premium or Enhanced one.
// Never the phone's compact robot voice: then the words stay on the screen. Everything is made on the device: no word he hears is sent anywhere.
import { speechText } from './speech-text.js';
import { shaper, loud, RATE } from './say-dsp.js';
import { VOICES, DEFAULT, BIG, CACHE, has, voiceOf } from './voices/voices.js';

const win = typeof window !== 'undefined' ? window : globalThis, KEY = 'jarvis.say', LOG = 'jarvis.say.device', OFF = 'jarvis.speak';
const safe = (f, d) => { try { return f(); } catch (e) { return d; } }, read = (k) => safe(() => JSON.parse(localStorage.getItem(k)) || {}, {}), keep = (k, v) => safe(() => localStorage.setItem(k, JSON.stringify(v)));
const tell = (name, detail) => safe(() => win.dispatchEvent(new CustomEvent(name, { detail }))), sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));
const bare = (t) => String(t).toLowerCase().replace(/[’']/g, "'").replace(/[^a-z0-9']+/g, ' ').trim();
export { VOICES };

// ---------------------------------------------------------------- words in, whole sentences out ("$1,158.90", "9 a.m." and a list's "1." are not ends)
const ABBR = /(?:^|[\s(])(?:mr|mrs|ms|dr|st|vs|no|approx|e\.g|i\.e|etc|a\.m|p\.m|u\.s|inc|jan|feb|mar|apr|jun|jul|aug|sept?|oct|nov|dec|[a-z])\.$/i;
export function sentenceFeed() {
  let b = '', code = false;
  const cutAt = () => {
    for (let i = 0; i < b.length; i++) {
      const c = b[i]; if (c === '\n') return i + 1; if (c !== '.' && c !== '!' && c !== '?') continue;
      let j = i + 1; while (j < b.length && /["')\]*_”’]/.test(b[j])) j++;
      if (j >= b.length) return -1; if (!/\s/.test(b[j])) continue;                       // "$1,158." may go on as "$1,158.90": wait for the next letter
      if (c === '.' && (ABBR.test(b.slice(0, i + 1)) || /^\s*\d+\.$/.test(b.slice(0, i + 1)))) continue;
      return j;
    }
    return -1;
  };
  const tidy = (s) => { if (/^\s*```/.test(s)) { code = !code; return ''; } return code ? '' : s.replace(/\s+/g, ' ').trim(); }, real = (s) => /[a-z0-9]/i.test(s);
  return { push(t) { b += String(t == null ? '' : t); const l = []; let i; while ((i = cutAt()) > 0) { const s = tidy(b.slice(0, i)); b = b.slice(i); if (real(s)) l.push(s); } return l; }, end() { const s = tidy(b); b = ''; return real(s) ? [s] : []; } };
}
export const allSentences = (t) => { const f = sentenceFeed(); return f.push(t).concat(f.end()); };
/** words that arrive in pieces (an AI still thinking) -> whole sentences, each as soon as it is complete. A list is a list of finished lines */
export async function* whole(words) {
  const list = typeof words === 'string' ? [words] : words, lines = Array.isArray(list), f = sentenceFeed(); let last = '', priv = false;
  for await (const x of list) {
    const t = String((typeof x === 'string' ? x : x && x.text) || ''); if (lines) { yield { text: t, private: !!(x && x.private) }; continue; }
    if (x && x.private) priv = true; const got = f.push((/[.!?]$/.test(last) && /^[A-Z]/.test(t) ? ' ' : '') + t); last = t || last;
    if (/\s\S*[^\s\d][.!?]["')\]]*$/.test(t) && !ABBR.test(t)) got.push(...f.end());                                    // a whole sentence in one piece does not wait for the next one
    for (const text of got) yield { text, private: priv };
  }
  for (const text of f.end()) yield { text, private: priv };
}
/** a very long sentence is cut where a person would breathe */
const breaths = (s) => { const l = []; while (s.length > 240) { const h = s.slice(0, 220), i = Math.max(h.lastIndexOf(', '), h.lastIndexOf('; '), h.lastIndexOf(': ')), k = i > 60 ? i + 1 : h.lastIndexOf(' ') > 0 ? h.lastIndexOf(' ') : 220; l.push(s.slice(0, k)); s = s.slice(k).trim(); } return l.concat(s); };

// ---------------------------------------------------------------- what he picked
const QUIET = 0.15, LOUD = 2;
export function settings() { const s = read(KEY); return { voice: VOICES[s.voice] ? s.voice : DEFAULT, speed: Math.max(0.75, Math.min(1.35, +s.speed || 1)), vol: s.vol > 0 ? Math.max(QUIET, Math.min(LOUD, +s.vol)) : 1, sounds: s.sounds !== false, out: s.out || '', mic: s.mic || '', full: s.full || '' }; }
export function set(x) { keep(KEY, { ...settings(), ...x }); if (x.voice) { for (const w of ['small', 'big']) if (eng[w].on) load(w); } if (x.out !== undefined) route(); if (gain) gain.gain.value = 0.625 * settings().vol; if (job && x.speed) job.speed(settings().speed); tell('jarvis:say', settings()); }
/** "louder", "quieter", "slower", "faster", "whisper", "normal voice" (c = voiceCommand's answer): done at once, also in the middle of a sentence. -> what is true now, in one plain line.
    A page has its own loudness only; the phone's volume belongs to the buttons on its side, and that is said when his "louder" ends there */
export function tune(c) {
  const s = settings(), IOS = safe(() => /iPad|iPhone|iPod/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1), false), keys = IOS ? 'A web page cannot turn up the iPhone itself: use the buttons on its side.' : 'For more, turn up the device itself.';
  if (c.do === 'speed') { set({ speed: Math.round((s.speed + c.by) * 100) / 100 }); return settings().speed === s.speed ? (c.by < 0 ? 'That is as slow as I go.' : 'That is as fast as I go.') : c.by < 0 ? 'Slower it is.' : 'A little faster.'; }
  if (c.do !== 'soft') return ''; if (!c.by) { set({ vol: c.on ? 0.4 : 1 }); return c.on ? 'I\'ll keep it down.' : 'Back to my normal voice.'; }
  const top = byPhone ? 1 : LOUD, was = Math.min(top, s.vol), to = Math.max(QUIET, Math.min(top, Math.round(was * (c.by > 0 ? 1.4 : 0.7) * 100) / 100)); set({ vol: to });
  if (to === was) return c.by > 0 ? `That is as loud as I go. ${keys}` : 'That is as quiet as I go.';
  return (c.by > 0 ? 'A little louder.' : 'A little quieter.') + (byPhone && IOS ? ' If you hear no difference, use the buttons on the side: this is the iPhone\'s own voice.' : '');
}
/** his speaker switch, the same on every page */
export const isOn = () => safe(() => localStorage.getItem(OFF) !== 'off', true);
export function turn(on) { safe(() => localStorage.setItem(OFF, on ? 'on' : 'off')); if (!on) stop(); return isOn(); }

// "pronounce Kwame as Kwah may": a name he says wrong is said right from then on, on every page of this device
const NAMES = 'jarvis.say.names'; export const names = () => read(NAMES);
/** as = '' forgets it. -> the line that says so */
export function teach(word, as) {
  const w = String(word || '').trim().slice(0, 40), a = String(as || '').replace(/[^\p{L}\p{N}' -]+/gu, ' ').trim().slice(0, 60), l = names(), k = w.toLowerCase(); if (!w) return '';
  if (!a) { const had = l[k]; delete l[k]; keep(NAMES, l); return had ? `I say ${w} my own way again.` : `I was not told how to say ${w}.`; }
  l[k] = a; const all = Object.keys(l); if (all.length > 200) delete l[all[0]]; keep(NAMES, l); return `Got it: ${w}.`;
}
const spelled = (t) => { const l = names(), all = Object.keys(l); if (!all.length) return t; return t.replace(new RegExp('(^|[^\\p{L}\\p{N}])(' + all.sort((a, b) => b.length - a.length).map((x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')(?![\\p{L}\\p{N}])', 'giu'), (m, p, w) => p + l[w.toLowerCase()]); };

// ---------------------------------------------------------------- the two sizes of the voice, each in its own worker
const eng = { small: { got: 0, of: 0, pace: 0 }, big: { got: 0, of: 0, pace: 0 } }, orders = new Map(); let nr = 0, readyP = null;
const news = () => tell('jarvis:voice-load', progress());
/** his full voice is about 70 MB. No browser on an iPhone tells whether he is on Wi-Fi, so it only comes after his yes: fullVoice(true) now, fullVoice(false) not now */
const ASK = 'Shall I get my full voice? 70 MB, best on Wi-Fi. Until then I use my quick one.';
export function fullVoice(yes) { keep(KEY, { ...settings(), full: yes ? 'yes' : 'no' }); if (yes) { keep(LOG, {}); eng.big.no = ''; ready().then(second); } news(); }
export function progress() {
  const s = eng.small, b = eng.big, one = s.on ? (b.on || !b.of || b.no ? null : b) : s, part = one ? (one.of ? one.got / one.of : 0) : 1;
  const line = !one || !one.of || (one === s && s.no) || one.kept ? '' : `${one === s ? 'Getting my voice' : 'Getting my best voice'}: ${Math.floor(part * 100)}%${one === s ? '' : '. Only once.'}`;
  return { part, line, small: !!s.on, big: !!b.on, pace: { small: s.pace, big: b.pace }, slow: b.no === 'slow', ask: !!s.on && !b.p && !b.kept && !b.no && settings().full !== 'yes' ? ASK : '', asked: !!settings().full };
}
function load(what) {
  const e = eng[what], voice = settings().voice;
  if (e.p && e.voice === voice) return e.p;
  if (e.stuck > 1) { e.no = 'stuck'; return Promise.resolve(false); }
  e.voice = voice; e.on = false; e.no = '';
  if (navigator.webdriver && !win.__humming) { e.no = 'test'; return (e.p = Promise.resolve(false)); }          // our own browser tests never start the real voice by opening a page; tests/fixtures/humming_voice.js stands in
  if (!e.w) {
    e.w = safe(() => new Worker(new URL('./say-worker.js', import.meta.url), { type: 'module', name: 'voice-' + what }), null);
    if (!e.w) { e.no = 'old'; return (e.p = Promise.resolve(false)); }
    e.w.onerror = () => { e.no = 'broken'; if (e.ok) e.ok(false); for (const [id, o] of orders) if (o.what === what) { orders.delete(id); o.end(false); } news(); };
    e.w.onmessage = ({ data: m }) => {
      const o = orders.get(m.id);
      if (m.t === 'pcm') { if (o) o.piece(m.pcm); } else if (m.t === 'got') { e.got = m.got; e.of = m.of; const n = Math.floor(100 * m.got / m.of); if (n !== e.pc) { e.pc = n; news(); } }
      else if (m.t === 'ready') { if (m.voice !== e.voice) return; e.on = true; e.pace = m.pace; if (e.ok) e.ok(true); news(); }
      else if (m.t === 'end') { if (m.pace) e.pace = m.pace; if (o) { orders.delete(m.id); o.end(true); } }
      else if (m.t === 'fail') { if (o) { orders.delete(m.id); o.end(false); } else { e.no = m.why; e.p = null; if (e.ok) e.ok(false); news(); } }
    };
  }
  e.p = new Promise((ok) => { e.ok = ok; }); e.w.postMessage({ t: 'load', what, voice }); return e.p;
}
/** the first call starts everything: the ready-made lines, the small voice, then the big one while nothing is being said. -> can he speak in his real voice? */
export function ready() {
  if (!readyP) readyP = (async () => {
    lines(); safe(() => { caches.delete('olympus-voice-v1'); caches.delete('olympus-voice-clips-v1'); if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); });       // the voice before this one: 90 MB back
    eng.small.kept = await has(VOICES[settings().voice].small).catch(() => false);
    const ok = await load('small'); if (!ok) readyP = null; second(); return ok;
  })();
  return readyP;
}
// The big voice only where it can keep up. A device that is too slow for it, or closed the page while loading it (too little memory), is remembered and left alone for a month.
async function second() {
  const d = read(LOG), saver = safe(() => navigator.connection && (navigator.connection.saveData || /2g|3g/.test(navigator.connection.effectiveType)), false);
  if (saver || eng.big.p || (d.no && Date.now() - d.no < 30 * 864e5)) { if (d.no) eng.big.no = 'slow'; return; }
  eng.big.kept = await has(BIG.model).catch(() => false); if (!eng.big.kept && settings().full !== 'yes') { news(); return; }
  if (d.trying > 1) { keep(LOG, { no: Date.now() }); eng.big.no = 'slow'; return; }
  while (job) await sleep(500);
  if (eng.big.kept) keep(LOG, { ...d, trying: (d.trying || 0) + 1 }); const ok = await load('big');
  if (ok && eng.big.pace > 0.85) { eng.big.w.terminate(); Object.assign(eng.big, { on: false, no: 'slow', w: null }); keep(LOG, { no: Date.now(), pace: eng.big.pace }); news(); return; }
  keep(LOG, ok ? { good: Date.now(), pace: +eng.big.pace.toFixed(2) } : {});
}
/** the size this answer is spoken with; '' = none is here yet */
async function size() {
  const b = eng.big, s = eng.small, fit = () => b.on && b.pace < 0.85;
  if (s.stuck > 1) return fit() ? 'big' : '';
  if (!s.p) ready();
  if (!fit() && read(LOG).good && !b.no) await Promise.race([b.p || sleep(900), sleep(900)]);                       // it was good here before and is only being opened
  if (fit()) return 'big';
  if (!s.on) await Promise.race([(async () => { while (!s.p && !s.no) await sleep(30); return s.p; })(), sleep(6000)]);
  return s.on ? 'small' : '';
}
/** one sentence, made here. onpiece(24 kHz sound) as it comes -> { done: Promise<bool>, stop } */
function make(what, text, onpiece, voice) {
  const id = ++nr, e = eng[what]; let end, dog = 0; const done = new Promise((ok) => { end = (x) => { clearTimeout(dog); ok(x); }; });
  // 4 seconds without a sound: this engine hangs. It is ended, the next answer may start it once more, then it is left alone
  const watch = () => { clearTimeout(dog); dog = setTimeout(() => { if (!orders.delete(id)) return; safe(() => e.w.terminate()); Object.assign(e, { w: null, p: null, on: false, stuck: (e.stuck || 0) + 1 }); if (what === 'small') readyP = null; end(false); news(); }, 4000); };
  orders.set(id, { what, piece(p) { watch(); onpiece(p); }, end }); watch(); e.w.postMessage({ t: 'say', id, voice: voice || e.voice, text });
  return { what, done, stop() { if (orders.delete(id)) { if (e.w) e.w.postMessage({ t: 'stop', id }); end(false); } } };
}

// ---------------------------------------------------------------- the lines made beforehand
let listP = null; const packs = {}, made = new Map();
let listNow = null;
const lines = () => listP || (listP = fetch(new URL('./voices/lines.json', import.meta.url)).then((r) => r.json()).then((l) => { listNow = l; pack(settings().voice, l); return l; }).catch(() => { listP = null; return {}; }));
const pack = (v, l) => (l[v] ? packs[v] || (packs[v] = fetch(new URL('./voices/' + l[v].file, import.meta.url)).then((r) => r.arrayBuffer()).catch(() => { delete packs[v]; return null; })) : null);
/** a ready-made line as 24 kHz sound, or null */
export async function clip(text, voice) {
  const v = voice || settings().voice, l = await Promise.race([lines(), sleep(1500).then(() => ({}))]), at = l[v] && l[v].lines[bare(text)]; if (!at) return null;
  const k = v + '|' + bare(text); if (made.has(k)) return made.get(k);
  const all = await Promise.race([pack(v, l), sleep(2500).then(() => null)]); if (!all) return null;
  const O = win.OfflineAudioContext || win.webkitOfflineAudioContext; if (!O) return null;
  const b = await new Promise((ok, no) => { const p = new O(1, 1, RATE).decodeAudioData(all.slice(at[0], at[0] + at[1]), ok, no); if (p && p.then) p.then(ok, no); }).catch(() => null);
  if (b) remember(k, b.getChannelData(0)); return b && b.getChannelData(0);
}
const remember = (k, x) => { made.set(k, x); if (made.size > 60) made.delete(made.keys().next().value); };
/** how soon could he say this short line? 2 = at once (made beforehand, or already made here), 1 = his quick voice is here and makes it in a moment, 0 = not at all: then nobody should count on it */
export const can = (text) => { const v = settings().voice, b = bare(text); return made.has(v + '|' + b) || (listNow && listNow[v] && listNow[v].lines[b] && packs[v]) ? 2 : eng.small.on || eng.big.on ? 1 : 0; };
/** short lines he will need in a moment ("One second."), made while nobody waits, so they start at once later. Nothing is played, and nothing is downloaded that was not coming anyway */
export async function warm(texts) {
  if (!readyP || !isOn()) return; for (const t of texts) {
    const v = settings().voice, w = speechText(t) || t, k = v + '|' + bare(w); if (made.has(k) || await clip(t, v) || job || orders.size || !(eng.small.on || eng.big.on)) continue;
    const what = await size(); if (!what || job || (what === 'small' && voiceOf(v).depth !== 1)) continue; const all = []; if (!(await make(what, w, (p) => all.push(p)).done) || settings().voice !== v) continue;
    const y = new Float32Array(all.reduce((a, p) => a + p.length, 0)); let a = 0; for (const p of all) { y.set(p, a); a += p.length; } if (a) remember(k, y);
  }
}

// ---------------------------------------------------------------- the speaker
let byPhone = false, ctx = null, out = null, gain = null, ears = null, buf = null, mine = false, gone = false;
export function context() {
  const AC = win.AudioContext || win.webkitAudioContext; if (!AC) return null;
  if (!ctx || ctx.state === 'closed') {
    ctx = safe(() => new AC(), null); if (!ctx) return null;
    out = ctx.createDynamicsCompressor(); out.threshold.value = -22; out.ratio.value = 2.5; out.attack.value = 0.004; out.release.value = 0.18; ears = ctx.createAnalyser(); ears.fftSize = 1024; buf = new Float32Array(1024);
    gain = ctx.createGain(); gain.gain.value = 0.625 * settings().vol;
    const round = ctx.createWaveShaper(), cv = new Float32Array(4097); for (let i = 0; i < cv.length; i++) { const x = (i / 2048 - 1) * 2, a = Math.abs(x); cv[i] = Math.sign(x) * (a < 0.8 ? a : 0.8 + 0.19 * Math.tanh((a - 0.8) / 0.19)); } round.curve = cv;          // "louder" bends the peaks softly, it never crackles; at his normal loudness nothing changes
    // THE WAY TO THE SPEAKER, one list: on 12-31 its last step stood behind a comment and he was mute from noon to evening. A missing step is now a missing word in this
    // list, and then nothing plays at all (tests/test_say_heard.cjs and tests/test_n0101_voice_pages.cjs listen at the destination)
    [out, gain, round, ears, ctx.destination].reduce((from, to) => { from.connect(to); return to; });
    route();
  }
  return ctx;
}
/** which speaker (Chrome and Edge; an iPhone decides that itself). A chosen one that is unplugged while he speaks: he pauses, private words never jump to the room */
export async function outputs() { const l = await safe(() => navigator.mediaDevices.enumerateDevices(), Promise.resolve([])).catch(() => []); return ctx && ctx.setSinkId ? l.filter((d) => d.kind === 'audiooutput' && d.deviceId) : []; }
async function route() { const id = settings().out; gone = false; if (ctx && ctx.setSinkId) await ctx.setSinkId(id).catch(() => { gone = true; }); return !gone; }
safe(() => navigator.mediaDevices.addEventListener('devicechange', async () => { const id = settings().out; if (!id || !ctx || !ctx.setSinkId) return; const here = (await outputs()).some((d) => d.deviceId === id); if (!here && !gone) { gone = true; if (job) job.handle.pause(); tell('jarvis:speaker', { gone: true, line: 'Your headphones went away, so I stopped reading. The words are on the screen.' }); } else if (here && gone) { route(); tell('jarvis:speaker', { gone: false, line: '' }); } }));
const session = () => safe(() => { if (navigator.audioSession && navigator.audioSession.type === 'auto') { navigator.audioSession.type = 'playback'; mine = true; } });          // an iPhone on silent still lets him speak
// After a call an iPhone can say "running" while its clock stands still, and then nothing is ever heard again: such a speaker is thrown away and a new one is opened
let seenT = -1, seenAt = 0;
const look = () => { if (ctx) { seenT = ctx.currentTime; seenAt = performance.now(); } }, drop = () => { const c = ctx; ctx = null; seenT = -1; if (c) safe(() => { const p = c.close(); if (p && p.catch) p.catch(() => null); }); };
const frozen = () => !!ctx && ctx.state === 'running' && seenT > 0 && ctx.currentTime === seenT && performance.now() - seenAt > 600;
function open() {
  if (frozen()) drop(); const c = context(); if (!c) return false;
  safe(() => { if (c.state !== 'running') c.resume().catch(() => null); const s = c.createBufferSource(); s.buffer = c.createBuffer(1, 1, c.sampleRate); s.connect(c.destination); s.start(0); });
  look(); return true;
}
export function unlock() { const c = open(); ready(); if (!c) return false; session(); return true; }
async function awake(second) {
  if (frozen()) drop(); const c = context(); if (!c) return false; session(); const touched = safe(() => navigator.userActivation.hasBeenActive, false);
  if (c.state !== 'running') { safe(() => c.resume().catch(() => null)); for (let i = 0; i < (touched ? 25 : 12) && c.state !== 'running'; i++) await sleep(40); } if (c.state !== 'running') return false;
  const t = c.currentTime; for (let i = 0; i < (t ? 20 : 80) && c === ctx && c.currentTime === t; i++) await sleep(25); if (c === ctx && c.currentTime === t) { drop(); return second ? false : awake(true); }          // its clock has not moved for half a second (a brand-new one may take longer to start): a new speaker, once
  look(); return true;
}
if (typeof document !== 'undefined') document.addEventListener('visibilitychange', () => { if (!document.hidden) { if (ctx && ctx.state !== 'running') safe(() => ctx.resume().catch(() => null)); if (job) job.wake(true); } });

// THE NEXT TAP. A call, a locked screen, Siri or another app takes the sound away, and only a tap gives it back. Every page that speaks gets this by itself: a tap opens the speaker
// again, and an answer the phone did not let him say is said then (a tap on empty page; a tap on a button or a field means he has moved on). keepOpen() = open it at the first tap already
let late = null, eager = false; const LATE = 120e3;
export const keepOpen = () => { eager = true; };
/** the answer that waits for his tap, or '' */
export const waiting = () => (late && Date.now() - late.at < LATE ? late.text : '');
function tapped(e) {
  const may = isOn() || !!job; if (!may) return; if (!ctx ? eager || waiting() : ctx.state !== 'running' || frozen()) open();
  if (!waiting() || e.type !== 'pointerup') return; const x = late, on = safe(() => e.composedPath(), []) || [];
  if (on.some((n) => n && n.matches && n.matches('a[href],button,input,textarea,select,summary,label,[role="button"],[contenteditable]'))) { late = null; return; }
  setTimeout(() => { if (late === x && !job && isOn() && !document.hidden) { late = null; job = reply(x.text, { ...x.o, again: true }); } }, 150);          // pointerup: a scroll has none. The touchend behind it is what opens an iPhone's speaker
}
if (typeof win.addEventListener === 'function') {
  for (const k of ['touchend', 'pointerup', 'click', 'keydown']) win.addEventListener(k, tapped, { capture: true, passive: true });
  win.addEventListener('storage', (e) => { if (e.key === OFF && e.newValue === 'off') stop(); else if (e.key === KEY && gain) gain.gain.value = 0.625 * settings().vol; });          // switched off or made quieter on another page that is open
}
/** 0..1, measured from the sound that is playing right now */
export const level = () => { if (!job || !job.playing()) return 0; if (job.phone) return job.phone(); ears.getFloatTimeDomainData(buf); return loud(buf); };
/** 24 bands of a sound, low to high, 0..1 (about 90 Hz to 7 kHz), from an analyser into `to`. Only a real sound has them; made up = never */
export const BANDS = 24; let bins = null;
export function bandsOf(a, to = new Float32Array(BANDS)) {
  const n = a.frequencyBinCount; if (!bins || bins.length !== n) bins = new Uint8Array(n); a.getByteFrequencyData(bins); const hz = a.context.sampleRate / 2 / n;
  for (let i = 0, lo = 90; i < BANDS; i++) { const hi = lo * 1.2, x = Math.max(1, Math.floor(lo / hz)), y = Math.min(n, Math.max(x + 1, Math.ceil(hi / hz))); let m = 0; for (let k = x; k < y; k++) if (bins[k] > m) m = bins[k]; to[i] = Math.max(0, Math.min(1, (m / 255 - 0.34 + i * 0.004) * 1.75)); lo = hi; }
  return to;
}
/** the same 24 bands from bare samples (the microphone that is open anyway, for his words; never opened for looks) */
export function bandsIn(x, rate, to = new Float32Array(BANDS)) {
  const n = Math.min(x.length, 512), at = x.length - n; for (let i = 0, f = 98; i < BANDS; i++, f *= 1.2) { const w = 2 * Math.cos(2 * Math.PI * Math.min(f, rate * 0.48) / rate); let a = 0, b = 0; for (let k = 0; k < n; k++) { const c = x[at + k] + w * a - b; b = a; a = c; } const p = Math.sqrt(Math.max(0, a * a + b * b - w * a * b)) * 2 / n; to[i] = Math.max(0, Math.min(1, (20 * Math.log10(p + 1e-9) + 62 + i * 0.5) / 42)); }
  return to;
}
if (typeof window !== 'undefined') window.JBANDS = bandsIn;      // for whoever holds an open microphone already (voice-mode1.js): one line there, no import
const heard = new Float32Array(BANDS), bands = () => (!job || !job.playing() || job.phone || !ears || !ears.getByteFrequencyData ? undefined : safe(() => bandsOf(ears, heard), undefined));
export const rms = () => { if (!job || !job.playing() || job.phone) return 0; ears.getFloatTimeDomainData(buf); let s = 0; for (const x of buf) s += x * x; return Math.sqrt(s / buf.length); };
export const speaking = () => !!job && job.playing(), busy = () => !!job, current = () => (job ? job.handle : null);

// the phone's own voice: a downloaded one only, on the phone itself, British men first; for an answer in another language one that speaks it
const own = (lang = 'en') => { const l = safe(() => win.speechSynthesis.getVoices(), []) || [], ok = l.filter((v) => /premium|enhanced/i.test(v.name + v.voiceURI) && v.lang.toLowerCase().startsWith(lang.slice(0, 2).toLowerCase()) && v.localService !== false); const n = (v) => (/GB/i.test(v.lang) ? 4 : 0) + (/daniel|arthur|oliver|malcolm|jamie|george/i.test(v.name) ? 2 : 0) + (/premium/i.test(v.name + v.voiceURI) ? 1 : 0); return ok.sort((a, b) => n(b) - n(a))[0] || null; };

// ---------------------------------------------------------------- saying it
let job = null;
export function stop() { late = null; const j = job; if (j) j.finish('stop'); return !!j; }
export function say(input, opts) { stop(); job = reply(input, opts || {}); return job.handle; }

function reply(input, o) {
  const L = [], nodes = new Set(), call = (f, ...a) => { if (typeof o[f] === 'function') safe(() => o[f](...a)); }, me = {}, show = (phase) => { if (o.lights !== false) tell('jarvis:saying', { phase, text: (L[cur] && L[cur].show) || '', i: cur }); };
  const abroad = o.lang && !/^en/i.test(o.lang) ? o.lang : '';
  let over = false, gave = false, on = false, held = false, begun = false, full = false, done = false, org = 0, zero = 0, end = 0, cur = -1, told = -1, queue = [], order = null, speed = o.speed || settings().speed, need = 0, lv = 0, frame = 0, raf = 0, clock = -1, alive = 0, used = '', wake = [], ended, first = 0;
  const poke = () => { const w = wake; wake = []; w.forEach((f) => f()); }, until = async (f) => { while (!over && !f()) await new Promise((ok) => wake.push(ok)); };
  const doneP = new Promise((ok) => { ended = ok; }), now = () => (on ? Math.max(zero, Math.min(end, ctx.currentTime - org)) : zero);
  const depth = (l) => l.depth || 1, spot = () => { const l = L[cur]; return l ? l.r0 + (now() - l.at) * speed : 0; };          // how many seconds into this sentence he is

  // 1. the words arrive: one text, a list of lines, or words that are still being thought of
  const add = (text, line, priv) => { const s = String(text || '').trim(); if (!s) return; for (const t of allSentences(s).flatMap(breaths)) { const w = abroad ? t : safe(() => speechText(safe(() => spelled(t), t)), t) || t; L.push({ show: t, say: w, line, priv: !!priv || !!o.private, raw: [], n: 0, r0: 0, at: 0, words: t.split(/\s+/).filter(Boolean) }); } poke(); };
  async function words() {
    try { let i = 0; for await (const x of whole(input)) { if (over) return; add(x.text, i++, x.private); } } catch (e) { me.why = 'words'; }
    done = true; poke();
  }
  // 2. the sound is made, at most 20 seconds ahead of the voice
  async function sound() {
    let what = null;
    for (let i = 0; ; i++) {
      await until(() => L[i] || done); if (over || gave || !L[i]) break;
      const l = L[i]; if (l.lead) continue; if (abroad) { full = true; await phone(i); return; } const v = o.voice || settings().voice, k = v + '|' + bare(l.say); let x = made.get(k) || await clip(l.show, v); if (over || gave) return;
      if (!x) {
        if (what === null || !what) what = await size(); if (over || gave) return;
        if (!what) { full = true; poke(); await until(() => !on || now() >= end - 0.01); if (!over) await phone(i); return; }
        l.depth = what === 'small' ? voiceOf(v).depth : 1; const all = [];
        used = what; order = make(what, l.say, (p) => { all.push(p); piece(l, p); }, o.voice); order.i = i; const ok = await order.done; order = null; if (over || gave) return;
        if (!ok && !l.n) { if (what === 'big') { eng.big.pace = 9; what = 'small'; i--; continue; } what = ''; full = true; await phone(i); return; }
        if (ok && !l.priv && l.n < 12 * RATE && (l.depth || 1) === 1) { const y = new Float32Array(l.n); let a = 0; for (const p of all) { y.set(p, a); a += p.length; } remember(k, y); }
      } else piece(l, x);
      l.made = true; lay1(l); tryStart();
      await until(() => end - now() < 20 || !on); if (over) return;
    }
    if (gave) return; full = true; tryStart(); if (!L.length) me.finish('end');
  }
  function piece(l, p) { l.raw.push(p); l.n += p.length; lay1(l, p); tryStart(); }
  // 3. it is laid on the device's clock, piece after piece, at his speed
  function lay1(l, p) {
    if (l.laid) return; const i = L.indexOf(l); if (i > 0 && !L[i - 1].laid) return;                           // an earlier sentence was jumped back to: its turn comes when that one is laid
    if (!l.sh) { l.sh = shaper(speed, depth(l), ctx.sampleRate); l.at = end; }
    if (p) put(l.sh.push(p)); if (l.made && !l.laid) { put(l.sh.end()); l.laid = true; l.to = end; }
  }
  function put(x) { if (!x.length) return; const b = ctx.createBuffer(1, x.length, ctx.sampleRate); b.getChannelData(0).set(x); const q = { b, at: end }; end += x.length / ctx.sampleRate; if (on) node(q); else queue.push(q); }
  function node(q) { const n = ctx.createBufferSource(), t = org + q.at, late = ctx.currentTime - t; n.buffer = q.b; n.connect(out); n.onended = () => nodes.delete(n); nodes.add(n); if (late > 0) n.start(0, Math.min(late, q.b.duration)); else n.start(t); }
  const silence = () => { for (const n of nodes) { n.onended = null; safe(() => n.stop()); safe(() => n.disconnect()); } nodes.clear(); };
  /** everything again from sentence i, `sec` seconds into it: a pause, a jump and a new speed are all this one thing */
  function lay(i, sec) {
    silence(); on = false; zero = end = 0; queue = []; cur = i;
    for (const l of L) { l.sh = null; l.laid = false; } for (let k = 0; k < i; k++) L[k].laid = true;
    for (let k = i; k < L.length && (L[k].n || L[k].made); k++) { const l = L[k]; l.r0 = k === i ? Math.max(0, sec || 0) : 0; let skip = Math.round(l.r0 * RATE); l.sh = shaper(speed, depth(l), ctx.sampleRate); l.at = end; for (const p of l.raw) { if (skip >= p.length) { skip -= p.length; continue; } put(l.sh.push(p.subarray(skip))); skip = 0; } if (l.made) { put(l.sh.end()); l.laid = true; l.to = end; } else break; }
    poke();
  }
  // Starts when enough is made that it will not run dry: a quick device at once, a slow one after two whole sentences
  function tryStart() {
    if (over || on || held || end <= zero) return; const pace = used ? eng[used].pace : 0, slow = pace > 0.85, enough = need || (pace < 0.4 ? 0.2 : 0.6);
    if (!full && (slow ? L.filter((l) => l.made && l.at >= zero).length < 2 : end - zero < enough) && !(L.length && L.every((l) => l.made))) return;
    org = Math.ceil((ctx.currentTime + 0.04) * ctx.sampleRate) / ctx.sampleRate - zero; on = true; const q = queue; queue = []; q.forEach(node); if (!begun) { begun = true; first = performance.now() - t0; lastFirst = first; lastUsed = used; byPhone = false; call('onstart'); } poke();
  }
  // 4. sixty times a second: which sentence, which word, how loud
  const where = (l, t) => { const sec = l.r0 + (t - l.at) * speed, all = l.made ? l.n / RATE : Math.max(l.n / RATE, l.say.length / 15); return Math.max(0, Math.min(1, sec / Math.max(0.2, all - 0.3))); };
  function tick(back) {
    if (back === true) alive = performance.now();          // he was away: the clock gets its time to start again
    if (over) return; clearTimeout(frame); frame = setTimeout(tick, 250); if (win.requestAnimationFrame && !raf) raf = win.requestAnimationFrame(() => { raf = 0; tick(); }); poke();
    const t = now(), v = level(); lv += (v - lv) * (v > lv ? 0.5 : 0.12); if (lv < 0.004) lv = 0; const bd = bands(); if (o.lights !== false) tell('jarvis:level', { in: 0, out: +lv.toFixed(3), est: !!me.phone, bands: bd }); else if (bd) tell('jarvis:bands', { bands: bd });      /* in a talk the talk itself sends the loudness; the pitch comes from here */ call('onlevel', lv);
    if (!on || me.phone) return;
    if (ctx.currentTime !== clock) { clock = ctx.currentTime; alive = performance.now(); } else if (!document.hidden && performance.now() - alive > 900) { if (performance.now() - alive > 3500) { me.finish('blocked'); return; } safe(() => ctx.resume().catch(() => null)); }      // a call or another app took the sound
    for (let k = Math.max(0, cur); k < L.length && L[k].sh && L[k].at <= t + 0.001; k++) if (k > told) { cur = k; told = k; L[k].w = -1; if (!L[k].lead) { call('onsentence', L[k].show, k, L[k].line); show('on'); } if (k > 8) { L[k - 8].raw = []; L[k - 8].n = 0; } } else cur = k;
    spoken(L[cur], L[cur] ? where(L[cur], t) : 0);
    if (t >= end - 0.002) { if (full) { if (ctx.currentTime - org > end + 0.05) me.finish(me.last || 'end'); } else { zero = end; on = false; if (L.some((l) => !l.made)) need = Math.min(3, (need || 0.4) * 2); poke(); } }
  }
  function spoken(l, f) { if (!l || l.lead) return; const n = l.words.length, k = Math.min(n - 1, Math.floor(f * n)); if (k > (l.w === undefined ? -1 : l.w)) { l.w = k; const same = L.filter((x) => x.line === l.line), before = same.slice(0, same.indexOf(l)).reduce((a, x) => a + x.words.length, 0); call('onword', l.words[k], before + k, same.reduce((a, x) => a + x.words.length, 0), l.line); } }
  const left = (i) => L.slice(i).filter((l) => !l.lead).map((l) => l.show).join(' ');
  // no voice made here: the phone's own good one, else the words stay on the screen and one ready-made line says so
  async function phone(i) {
    clearInterval(dogT);
    const v = own(abroad || 'en'); zero = end; on = false;
    if (!v) { const c = i || o.quiet ? null : await Promise.race([clip('It is on your screen.'), sleep(1000).then(() => null)]); if (over) return; if (c) { const l = { show: '', say: '', lead: true, line: -1, words: [], raw: [], n: 0, r0: 0 }; L.length = 0; L.push(l); l.made = true; me.last = 'silent'; me.left = left(i); full = true; piece(l, c); return; } me.finish('silent'); return; }
    byPhone = true; let pulse = 0; me.phone = () => (on ? 0.2 + 0.5 * Math.exp(-(performance.now() - pulse) / 140) : 0);
    for (let k = i; ; k++) {
      await until(() => L[k] || done); if (over) return; if (!L[k]) break;
      await until(() => !held); if (over) return; const l = L[k]; cur = k;
      const r = await new Promise((ok) => { const u = new win.SpeechSynthesisUtterance(l.say), dog = setTimeout(() => ok('blocked'), 5000); u.voice = v; u.lang = v.lang; u.rate = speed; u.volume = Math.min(1, settings().vol); u.onstart = () => { clearTimeout(dog); on = true; pulse = performance.now(); if (!begun) { begun = true; call('onstart'); } if (k > told) { told = k; call('onsentence', l.show, k, l.line); show('on'); } }; u.onboundary = (e) => { pulse = performance.now(); spoken(l, (e.charIndex || 0) / l.say.length); }; u.onend = () => { clearTimeout(dog); ok('end'); }; u.onerror = () => { clearTimeout(dog); ok('end'); }; me.cutPhone = () => { clearTimeout(dog); ok('cut'); win.speechSynthesis.cancel(); }; win.speechSynthesis.speak(u); });
      on = false; if (over) return; if (r === 'cut') { k = cur - 1; continue; } if (r === 'blocked') { me.finish('blocked'); return; }
    }
    me.finish('end');
  }
  // his words are there and no sound of them comes for 6 seconds, whatever the reason: he stops waiting. They stand on the screen since the first moment
  let sign = performance.now(); const dogT = setInterval(async () => {
    const i = L.findIndex((l) => !l.lead); if (over || (i >= 0 && L[i].n)) { clearInterval(dogT); return; } if (i < 0 || held || document.hidden) { sign = performance.now(); return; }
    if (performance.now() - sign > 6000) { clearInterval(dogT); gave = full = true; if (order) order.stop(); poke(); await until(() => !on || now() >= end - 0.01); if (!over) phone(i); }
  }, 250);
  const t0 = performance.now(), slowT = setTimeout(async () => { if (over || begun || L.length > 1 || typeof input === 'string' || Array.isArray(input) || end) return; const c = await clip('One moment.'); if (c && !over && !begun && !end && !L.length) { const l = { show: '', say: '', lead: true, line: -1, words: [], raw: [], n: 0, r0: 0, made: true }; L.push(l); piece(l, c); } }, 1800);       // thinking is never dead air
  Object.assign(me, {
    playing: () => on && !over, wake: tick,
    speed(v) { const sec = spot(); speed = v; if (!me.phone && L.length) { lay(Math.max(0, cur), sec); tryStart(); } },
    finish(why) {
      if (over) return; over = true; on = false; clearTimeout(frame); clearTimeout(slowT); clearInterval(dogT); silence(); if (order) order.stop(); if (me.cutPhone) me.cutPhone(); if (job === me) job = null; poke(); if (why === 'blocked') drop(); else look();
      if (safe(() => typeof input === 'object' && input.return, null)) safe(() => { const p = input.return(); if (p && p.catch) p.catch(() => null); });
      if (o.lights !== false) tell('jarvis:level', { in: 0, out: 0, est: false }); call('onlevel', 0); show('off');
      if (mine) setTimeout(() => { if (!job) safe(() => { navigator.audioSession.type = 'auto'; mine = false; }); }, 400);
      const r = { why, said: L.slice(0, told + 1).filter((l) => !l.lead).map((l) => l.show), left: me.left || left(Math.max(0, told + (why === 'end' ? 1 : 0))), private: L.some((l) => l.priv), first }; if (why === 'blocked' && typeof input === 'string' && !o.force && !o.again && isOn()) late = { text: r.left || input, o, at: Date.now() }; call('onend', r); ended(r);
    },
    handle: {
      stop: () => me.finish('stop'), done: doneP,
      pause() { if (over || held) return false; held = true; if (me.phone) { if (me.cutPhone) me.cutPhone(); } else if (L.length && (on || end > zero)) lay(Math.max(0, cur), spot() - 0.15); show('paused'); return true; },
      resume() { if (over || !held) return false; held = false; poke(); tryStart(); show('on'); return true; },
      /** the next sentence, or -1 = the one before (or this one again when he is well into it) */
      skip(n) {
        if (over || !L.length) return false; const c = Math.max(0, cur), back = n < 0 && L[c] && on && now() - L[c].at > 1.5; let to = Math.max(0, Math.min(L.length, back ? c : c + (n < 0 ? -1 : 1))); if (n < 0 && !L[to].n) to = c;
        if (to >= L.length && done) { me.finish('end'); return true; } told = to - 1; if (me.phone) { cur = to; if (me.cutPhone) me.cutPhone(); return true; }
        if (order && order.i < to) order.stop(); lay(to, 0); tryStart(); return true;
      },
      paused: () => held, at: () => cur,
    },
  });
  if (!isOn() && !o.force) { queueMicrotask(() => me.finish('off')); return me; }
  (async () => { words(); if (!(await awake())) { me.finish(own() && !win.AudioContext ? 'silent' : 'blocked'); return; } if (over) return; if (gone) { me.finish('silent'); return; } tick(); sound(); })();
  return me;
}
let lastFirst = 0, lastUsed = '';
export const stats = () => ({ ...progress(), first: Math.round(lastFirst), used: lastUsed, ctx: ctx ? ctx.state : '', rate: ctx ? ctx.sampleRate : 0, cache: CACHE });
