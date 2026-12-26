// JARVIS's voice studio (2026-12-26): one place that decides HOW he sounds, on every page. tts.js createSpeaker({}) (the JARVIS page, the
// supercomputer, JARVIS on every page) and the hands-free talk (voice-engines.js) ask here, so a pick on the Voice page counts everywhere.
//
//   three voices      George (British man), Michael (American man), Heart (American woman): the free on-device model (neural-voice.js). Until
//                     it is on this phone, the phone's own closest voice speaks. Nothing big downloads unless he taps "Get the real voice".
//   the first word    short lines made beforehand (voices/<voice>.bin, tools/jarvis_voice): "Right.", "Let's see." start at once while the
//                     model makes the answer; whole everyday lines never wait at all
//   night             10 PM to 7 AM he speaks low and breathy (voice-whisper.js); "On" = a full whisper; "Off" = never
//   speed, sounds     .85 / 1 / 1.15; small sounds for "I hear you" and "bye" (voice-sounds.js)
//
//   import { studio, PEOPLE } from './voice-studio.js';
//   const V = studio();                      one per page
//   V.get() -> { person, night, speed, sounds, opener }      V.set({ ... })      V.quiet() -> '' | 'soft' | 'whisper'
//   V.cloud(ctx) · V.prosody · V.player · V.phoneCfg(voices)    what tts.js takes       V.clip(role | text, person?) -> Promise<Blob | null>
//   V.premake(text) -> Promise<bool>        a known text (the briefing) made ahead, so it starts at once in the real voice
//   V.ready() · V.download(cb) · V.state()   the real voice     V.first(ms) / V.lastFirst()   how fast the last first word was
// Events on window: 'jarvis:voice' { person, night, speed, ... } after a change. Nothing leaves the phone.
// iPhone Safari 16: plain ES2020, no regex lookbehind, no nullish or optional chaining.

import { createNeuralVoice, createPlayer, floatToWav, voiceMode, setVoiceMode } from './neural-voice.js';
import { createSpeechText } from './speech-text.js';
import { whisper } from './voice-whisper.js';

export const PEOPLE = {
  george: { id: 'george', name: 'George', line: 'British. Calm, low, exact.', kokoro: 'bm_george', gender: 'm', lang: /^en[-_]gb/i },
  michael: { id: 'michael', name: 'Michael', line: 'American. Warm and steady.', kokoro: 'am_michael', gender: 'm', lang: /^en[-_]us/i },
  heart: { id: 'heart', name: 'Heart', line: 'American. Bright and close.', kokoro: 'af_heart', gender: 'f', lang: /^en[-_]us/i },
};
export const STUDIO_KEY = 'jarvis.voiceStudio', FIRST_KEY = 'jarvis.voice.first';
export const NIGHT = { from: 22, to: 7 };
const DEF = { person: 'george', night: 'auto', speed: 1, sounds: true, opener: true };
const safe = (f, d) => { try { return f(); } catch (_) { return d; } };
const norm = (t) => String(t || '').toLowerCase().replace(/[^a-z0-9' ]+/g, ' ').replace(/\s+/g, ' ').trim();
const FEMALE = /\b(ava|zoe|allison|samantha|serena|kate|susan|stephanie|evelyn|nicky|joelle|noelle|tessa|moira|karen|fiona|veena|catherine|martha|isha|hazel|zira|heera|aria|jenny|sonia|libby|michelle|emma|ana|natasha|clara|female)\b/i;
const MALE = /\b(daniel|alex|tom|aaron|arthur|oliver|rishi|gordon|lee|evan|nathan|malcolm|george|jamie|guy|ryan|david|mark|christopher|eric|roger|steffan|thomas|harry|william|male)\b/i;

/** the phone's own voice closest to a person: the same kind of speaker first, then the accent, then the better recording */
export function phoneVoiceFor(person, list, score) {
  const p = PEOPLE[person] || PEOPLE.george; let best = null, top = 0;
  for (const v of Array.isArray(list) ? list : []) {
    const s0 = v && typeof score === 'function' ? score(v) : 1; if (!v || !(s0 > 0)) continue;                    // novelty and foreign voices: never
    const n = String(v.name || ''), id = n + ' ' + (v.voiceURI || ''), g = FEMALE.test(n) ? 'f' : MALE.test(n) ? 'm' : '';
    const s = (g === p.gender ? 100 : g ? 0 : 30) + (p.lang.test(String(v.lang || '')) ? 40 : 0) + (/premium/i.test(id) ? 30 : /enhanced|natural|neural/i.test(id) ? 20 : 0) + s0 / 100;
    if (s > top) { top = s; best = v; }
  }
  return best;
}
export const isNight = (h) => h >= NIGHT.from || h < NIGHT.to;
/** may this answer open with a short "Right."? Not when it already starts like a person would, or is only a word or two */
export function wantsOpener(text) {
  const t = norm(text);
  return t.split(' ').length >= 6 && !/^(right|okay|ok|alright|yes|no|sure|done|good (morning|afternoon|evening|night)|hi|hello|hey|here's|let's|let me|sorry|i'm sorry|well|so|one moment|thanks|you're welcome)\b/.test(t);
}

export function createStudio(opts) {
  const o = opts || {}, win = o.win || (typeof window !== 'undefined' ? window : {}), store = o.storage !== undefined ? o.storage : safe(() => win.localStorage, null);
  const doFetch = o.fetch || ((...a) => fetch(...a)), hour = () => (o.hour ? o.hour() : new Date().getHours());
  const base = o.base || new URL('./voices/', import.meta.url).href;

  // ---------------------------------------------------------------- his choices
  function get() {
    const c = safe(() => JSON.parse(store.getItem(STUDIO_KEY) || '{}'), {}) || {}, s = Object.assign({}, DEF, c);
    if (!PEOPLE[s.person]) s.person = DEF.person; if (['auto', 'on', 'off'].indexOf(s.night) < 0) s.night = 'auto';
    s.speed = s.speed >= 0.7 && s.speed <= 1.4 ? +s.speed : 1; s.sounds = s.sounds !== false; s.opener = s.opener !== false;
    return s;
  }
  function set(patch) {
    const p = patch || {}, next = Object.assign({}, get()); for (const k of Object.keys(DEF)) if (k in p) next[k] = p[k];
    safe(() => store.setItem(STUDIO_KEY, JSON.stringify(next)));
    if (p.person) safe(() => { const c = JSON.parse(store.getItem('jarvis.voiceCfg') || '{}') || {}; if (c.voice) { delete c.voice; store.setItem('jarvis.voiceCfg', JSON.stringify(c)); } store.removeItem('jarvis.vmVoice'); });      // the new pick wins over an old phone voice
    if (p.person || p.speed) { packs(next.person); warm(); }
    safe(() => win.dispatchEvent(new CustomEvent('jarvis:voice', { detail: get() })));
    return get();
  }
  const quiet = () => { const s = get(); return s.night === 'on' ? 'whisper' : s.night === 'auto' && isNight(hour()) ? 'soft' : ''; };
  const person = () => PEOPLE[get().person];

  // ---------------------------------------------------------------- the lines made beforehand
  let man = null; const packed = {}, lastOpen = [];
  const manifest = () => man || (man = doFetch(base + 'clips.json?v=1').then((r) => { if (!r.ok) throw new Error('clips ' + r.status); return r.json(); }).catch(() => { man = null; return null; }));
  function packs(id) {
    if (!packed[id]) packed[id] = manifest().then((m) => { const v = m && m.voices[id]; if (!v) throw new Error('no clips');
      return doFetch(base + v.file + '?v=1').then((r) => { if (!r.ok) throw new Error('clips ' + r.status); return r.arrayBuffer(); }).then((buf) => { const x = { buf, clips: v.clips, type: m.type }; packed[id].now = x; return x; }); }).catch(() => { delete packed[id]; return null; });
    return packed[id];
  }
  const cut = (p, c) => { const b = new Blob([p.buf.slice(c.at, c.at + c.len)], { type: p.type }); b.dur = c.ms; b.genMs = 0; b.cached = true; b.text = c.text; return b; };
  /** a line by its words, or one of a role ('open', 'wait', 'demo:money'); null when there is none */
  async function clip(what, who) {
    const p = await packs(who || get().person); if (!p) return null;
    return find(p, what);
  }
  function find(p, what) {
    const w = String(what || ''), demo = /^demo:(\w+)$/.exec(w);
    if (demo) { const c = p.clips.find((x) => x.role === 'demo' && x.id === demo[1]); return c ? cut(p, c) : null; }
    if (w === 'open' || w === 'wait') {
      const l = p.clips.filter((x) => x.role === w), fresh = l.filter((x) => lastOpen.indexOf(x.text) < 0), pool = fresh.length ? fresh : l; if (!l.length) return null;
      const c = pool[Math.floor(Math.random() * pool.length)]; lastOpen.push(c.text); if (lastOpen.length > 4) lastOpen.shift();     // never the same two in a row
      return cut(p, c);
    }
    const k = norm(w), c = p.clips.find((x) => norm(x.text) === k); return c ? cut(p, c) : null;
  }

  // ---------------------------------------------------------------- the night voice
  let actx = null;
  const context = () => { const A = win.AudioContext || win.webkitAudioContext; if (!actx && A) actx = safe(() => new (win.OfflineAudioContext || win.webkitOfflineAudioContext)(1, 1, 24000), null) || safe(() => new A(), null); return actx; };
  async function pcmOf(blob) {
    const ab = await blob.arrayBuffer();
    if (blob.type === 'audio/wav') { const v = new DataView(ab), rate = v.getUint32(24, true), n = (ab.byteLength - 44) >> 1, x = new Float32Array(n); for (let i = 0; i < n; i++) x[i] = v.getInt16(44 + i * 2, true) / 32768; return { x, rate }; }
    const c = context(); if (!c) return null;
    const b = await new Promise((ok, bad) => { const p = c.decodeAudioData(ab, ok, bad); if (p && p.then) p.then(ok, bad); });
    return { x: b.getChannelData(0), rate: b.sampleRate };
  }
  /** the clip as it should sound right now: untouched by day, low and breathy at night, a whisper when he asked for one */
  async function shape(blob, mode) {
    const q = mode === undefined ? quiet() : mode; if (!blob || !q) return blob;
    try {
      const p = await pcmOf(blob); if (!p) return blob;
      const y = whisper(p.x, p.rate, q === 'whisper' ? { breath: 1, gain: 0.9 } : { breath: 0.5, gain: 0.55 });
      const b = floatToWav(y, p.rate); b.dur = blob.dur || Math.round(y.length / p.rate * 1000); b.genMs = blob.genMs || 0; b.text = blob.text; return b;
    } catch (_) { return blob; }
  }

  // ---------------------------------------------------------------- the real voice (the on-device model)
  const progressTo = new Set();
  const nv = o.neural || createNeuralVoice({ storage: store, voice: () => person().kokoro, speed: () => get().speed, onProgress: (p) => progressTo.forEach((f) => safe(() => f(p))), onState: () => progressTo.forEach((f) => safe(() => f(nv.progress()))) });
  const player = o.player || createPlayer();
  const real = () => voiceMode(store) === 'ai';
  const had = () => nv.downloadedBefore();
  function warm() { if (real()) { packs(get().person); if (had() && nv.state() === 'idle') safe(() => nv.start()); } }
  function download(cb) { if (cb) progressTo.add(cb); setVoiceMode(store, 'ai'); packs(get().person); return nv.start(true).finally(() => progressTo.delete(cb)); }
  // sound already made this visit, by voice, speed and words: "say that again" and a briefing made ahead start at once, even on a slow phone
  const kept = new Map(), keyOf = (t) => get().person + '|' + get().speed + '|' + t;
  const keep = (k, b) => { kept.set(k, b); while (kept.size > 48) kept.delete(kept.keys().next().value); return b; };
  let ahead = 0;
  /** make a known text ahead of time, piece by piece while the page is quiet (the morning briefing). -> Promise<bool>: all of it is ready */
  async function premake(text) {
    const my = ++ahead; if (!real() || !had()) return false; if (!nv.ready() && !(await nv.start())) return false;
    const say = api.prosody.prepare(text);
    for (const p of nv.split(say)) { const k = keyOf(p.text); if (kept.has(k)) continue; if (my !== ahead) return false; try { keep(k, await nv.synth(p.text, {})); } catch (_) { return false; } }
    return true;
  }
  const PENDING_MS = 3500;
  /** what tts.js asks before each answer: the real voice when it can speak now (or in a moment), else null = the phone's own */
  function cloud(ctx) {
    if (!real()) return null;
    const text = ctx && ctx.text ? String(ctx.text) : '', ready = nv.ready(), P = packed[get().person], pack = P && P.now;
    const whole = pack && text ? find(pack, text) : null;
    const pieces = text ? nv.split(text) : [];
    if (!whole && pieces.length && pieces.every((p) => kept.has(keyOf(p.text)))) return { id: 'kokoro', key: 'x', voice: person().kokoro, label: 'AI voice', maxChars: 220, timeoutMs: 9000, queueAll: true, split: () => pieces, synth: (t) => shape(kept.get(keyOf(t))) };
    ahead++;                                             // a new answer goes first: making ahead stops
    let d = ready ? nv.descriptor(ctx) : null;
    const wait = !ready && had() ? nv.waitMs() : 0;
    if (!d && !ready && had()) { if (nv.state() === 'idle') safe(() => nv.start()); if (wait <= PENDING_MS && nv.fits((ctx && ctx.len) || 0, '')) d = { id: 'kokoro', key: 'x', voice: person().kokoro, label: 'AI voice', maxChars: 220, timeoutMs: 9000, queueAll: true, split: nv.split, timeoutFor: (i, t) => nv.timeoutFor(i, t) + (i === 0 ? wait : 0), synth: async (t, so) => { if (!nv.ready() && !(await nv.start())) throw new Error('The AI voice is not ready yet.'); return nv.synth(t, so); } }; }
    if (!d) { if (!whole || !had()) return null; d = { id: 'kokoro', key: 'x', voice: person().kokoro, label: 'AI voice', maxChars: 220, timeoutMs: 9000 }; }        // an everyday line needs no model
    if (whole) return Object.assign({}, d, { split: (t) => [{ text: t, pause: 0 }], queueAll: true, synth: () => shape(whole) });
    const parts = d.split(text), slow = parts.length && parts[0].text.length / 14 * nv.rtf() > 0.3;
    const lead = pack && get().opener && slow && wantsOpener(text) ? find(pack, 'open') : null;
    const made = d.synth;
    return Object.assign({}, d, { lead: lead ? { text: lead.text, pause: 60 } : null, leadMs: lead ? lead.dur : 0,
      synth: async (t, so) => (lead && t === lead.text ? shape(lead) : shape(await (find(pack || { clips: [] }, t) || kept.get(keyOf(t)) || made(t, so).then((b) => keep(keyOf(t), b))))) });
  }
  /** the phone's own voice: whose, how fast, how loud */
  function phoneCfg(list, score) {
    const s = get(), q = quiet(), c = safe(() => JSON.parse(store.getItem('jarvis.voiceCfg') || '{}'), {}) || {}, mine = typeof c.voice === 'string' && c.voice ? c.voice : '';
    const v = mine ? null : phoneVoiceFor(s.person, list, score), rate = (c.rate >= 0.5 && c.rate <= 2 ? +c.rate : 1) * s.speed, pitch = c.pitch >= 0.5 && c.pitch <= 2 ? +c.pitch : 1;
    return { voice: mine || (v ? v.name : ''), rate: rate * (q === 'whisper' ? 0.9 : q ? 0.95 : 1), pitch: pitch * (q ? 0.96 : 1), volume: q === 'whisper' ? 0.3 : q ? 0.5 : 1 };
  }

  // ---------------------------------------------------------------- how fast the first word came (the Voice page shows it)
  function first(ms, by) { if (ms >= 0 && ms < 60000) safe(() => store.setItem(FIRST_KEY, JSON.stringify({ ms: Math.round(ms), by, at: Date.now() }))); }
  const lastFirst = () => safe(() => JSON.parse(store.getItem(FIRST_KEY) || 'null'), null);
  // the iPhone plays a clip made later only through an element he has tapped awake: every tap offers it
  if (win.addEventListener && !o.neural) for (const g of ['touchend', 'pointerup', 'click', 'keydown']) safe(() => win.addEventListener(g, () => { if (real()) player.unlock(); }, { capture: true, passive: true }));
  warm();
  const api = { get, set, quiet, premake, person, clip, shape, cloud, phoneCfg, prosody: createSpeechText(), player, ready: () => nv.ready(), had, real, download, warm, nv, first, lastFirst,
    state: () => ({ state: nv.state(), pct: nv.progress().pct, error: nv.error(), had: had(), real: real(), rtf: nv.rtf(), quiet: quiet(), kept: kept.size }), onprogress: (f) => { progressTo.add(f); return () => progressTo.delete(f); } };
  return api;
}
let one = null;
export function studio(opts) { if (!one) one = createStudio(opts); return one; }
export default studio;
