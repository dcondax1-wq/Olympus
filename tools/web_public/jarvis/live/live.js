/* THE REAL TALK (night 2026-12-30): one Google Live session, from his tap to "good night". No page and no sound in here: everything outside comes in as `D`,
 * so the whole conversation runs in node against a pretend server (tests/live_server.cjs, tests/test_live_core.mjs). The protocol was read on Google's own pages
 * (aistudio.google.com/docs/live-api, /capabilities, /tools, /session-management, /api-errors, /api-key, api-reference/live) on 12-30 and field by field again on 12-31; no lane had a real key.
 *   createLive(D) -> L      L.start({ mode, greet }) -> { ok } | { ok: false, why, text }      L.stop(why)      L.state
 *   D.open(url) -> WebSocket      D.key() -> his free Google key (it goes into the socket's address and nowhere else: never into a log, an error or an event)
 *   D.setup({ mode, thread }) -> { text, tools, search, voice, lang, vocab }                 (who.js)
 *   D.tool(name, args, { said, id, signal }) -> what the model may know                         (ask.js decides what that is)
 *   D.player { play(Int16Array 24 kHz), clear(), left() ms, gain(0..1) }                     (sound.js)      L.drained() = the player ran empty
 *   D.filler({ said, tool, nth }) -> { text, pcm } | null      (2027-01-01) a few words in his own voice while Google is still thinking or a tool works: no dead air. Optional
 *   D.on(type, detail)      'state' { state }  'words' { who: 'you'|'jarvis', text, done }  'said' { text, echo }  'cut'  'line' { text, why }  'end' { why, text }  'back'
 * What goes out: his voice (16 kHz), pictures (one a second at most), typed words, tool answers. Muted = nothing of his goes out at all. */
import { patience, ending } from './endings.js?v=1';
export const MODELS = ['gemini-4-live', 'gemini-live-1'];          // both free; the second allows 20 talks a day
export const HOST = 'wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent';
export const T = { setup: 6000, setup2: 4000, tool: 9000, hand: 2600, signal: 120000, firm: 380, hum: { after: 5000, dip: 240, gap: 9000 }, settle: 700, noise: 2500, alive: 45000, park: 180000, rest: 150000, think: 9000, frame: 1000, fast: { done: 340, unsure: 900, open: 2300 }, stuck: { done: 2600, unsure: 3200, open: 4500 }, deaf: 2400, fill: 1500, fillCall: 180, fill2: 6500, back: [250, 1000, 3000, 6000, 9000], hold: 10000 };

/** what he reads and hears when it does not work: the real reason, in plain words, and what helps */
export const WHY = {
  no_key: 'I need your free Google key for this.',
  key: 'Google did not accept the key: copy it again from Google AI Studio and paste it here.',
  fresh: 'Google does not know this key yet: a new key can take a minute to wake up.',
  leaked: 'Google switched this key off because it was seen in public, so you need a new one.',
  scope: 'This key is not allowed to use the live voice from this page, so you need a new one.',
  project: 'Google wants something checked on the account behind this key: open Google AI Studio and look there.',
  down: 'Google\'s voice service is not answering right now.',
  quota: 'Google\'s free talks are used up for now.',
  model: 'Google does not offer the live voice on this key.',
  place: 'Google does not offer the live voice where this phone is right now.',
  offline: 'There is no signal, so I cannot reach Google.',
  slow: 'Google did not answer in time.',
  field: 'Google did not accept how I opened the talk, and that is mine to fix, not yours.',
  busy: 'Another talk with this key is still open on another device.',
  mic: 'The microphone is blocked for this site: allow it in the settings of the phone or the browser, then tap again.',
  micbusy: 'Another app is using the microphone: end the call or close that app, then tap again.',
  nomic: 'I do not find a microphone here, so type to me.',
  lost: 'The line to Google dropped and did not come back.',
  sound: 'This browser cannot play a live voice.',
  asked: 'The phone asked whether I may use the microphone, and nobody tapped Allow.',
  call: 'A call or another app took the microphone.',
};

/** Google's own words, short and without anything that could be a key, a link or a project number: shown when none of the sentences above fits */
export function quote(reason) { const t = String(reason || '').replace(/https?:\/\/\S+/g, '').replace(/\b(?:AIza|AQ\.)[\w.-]+/g, '').replace(/\S{33,}/g, '').replace(/\b\d{6,}\b/g, '').replace(/key=\S*/gi, '').replace(/["\u201c\u201d\n]+/g, ' ').replace(/!+/g, '.').replace(/\s+/g, ' ').trim(); return t.length > 130 ? t.slice(0, 127).replace(/\s\S*$/, '') + '...' : t; }
const NEWNAME = /unknown name|cannot find field|unknown (?:field|parameter)/i;
/** why a socket closed -> { why, again }. again: 'model' = the next model, 'lean' = the same without the optional fields, 'line' = the same once more, '' = tell him.
 * The codes are Google's: 1007 = a field it does not take, 1008 = key, model, place or two silent minutes, 1011 = the allowance or its own trouble */
export function readClose(code, reason) {
  const r = String(reason || '');
  if (NEWNAME.test(r)) return { why: 'field', again: 'lean' };                             // first: the unknown field may be called "sessionResumption" or "apiKey"
  if (/leaked|compromised/i.test(r)) return { why: 'leaked', again: '' };
  if (/location is not supported|not available in your (country|region|location)|unsupported (country|region|location)/i.test(r)) return { why: 'place', again: '' };
  if (/api key not valid|api[ _]?key[ _]?invalid|invalid api key|api key (?:has )?expired|api key not found|missing api key|unregistered callers/i.test(r)) return { why: 'key', again: '' };
  if (/referer|referrer|are blocked|unrestricted|key restriction|has not been used in project|service[ _]disabled|api .{0,40}(?:is )?disabled|insufficient authentication scopes/i.test(r)) return { why: 'scope', again: '' };
  if (/unauthenticated|\b401\b|authentication credential|invalid credential/i.test(r)) return { why: 'fresh', again: '' };
  if (/verif(?:y|ied|ication)|suspended|denied access|project .{0,30}(?:restricted|unavailable)|permission[ _]?denied|does not have permission|\b403\b/i.test(r)) return { why: 'project', again: '' };
  if (/concurrent|too many (open )?sessions/i.test(r)) return { why: 'busy', again: '' };
  if (/quota|resource[ _]?exhausted|rate[ _-]?limit|too many requests|billing|credits?\b|\b429\b/i.test(r)) return { why: 'quota', again: 'model', day: /per ?day|daily/i.test(r) };
  if (/inactivity/i.test(r)) return { why: 'idle', again: 'line' };
  if (/already[ _]?exists|handle|resum/i.test(r)) return { why: 'handle', again: 'line' };
  if (/not found|not supported for|no longer available|is not available|does not exist/i.test(r) && !/voice|language/i.test(r)) return { why: 'model', again: 'model' };
  if (code === 1007 || /invalid|unsupported|not supported|not implemented|unimplemented|precondition|bad request/i.test(r)) return { why: 'field', again: 'lean' };
  if (/unavailable|overloaded|high demand|internal|deadline|try again later|\b50[0-4]\b/i.test(r) || code === 1011) return { why: 'down', again: 'model' };
  if (code === 1008) return { why: 'field', again: 'lean' };
  return { why: 'lost', again: 'line' };
}

/** the optional parts of the first message, and the names Google may use for them when it refuses one */
export const OPTIONAL = { languageCode: /language[ _]?codes?|bcp-?47/i, customVocabulary: /custom[ _]?vocabulary/i, behavior: /behaviou?r|blocking/i, googleSearch: /google[ _]?search/i, contextWindowCompression: /context[ _]?window|sliding[ _]?window|compression/i, sessionResumption: /session[ _]?resumption/i, realtimeInputConfig: /realtime[ _]?input[ _]?config|activity[ _]?detection|sensitivity|silence[ _]?duration|prefix[ _]?padding/i, voiceName: /voice(?![ _]activity)/i };
export const named = (reason) => (NEWNAME.test(reason) || /invalid|unsupported|not supported|not found|not available/i.test(reason) ? Object.keys(OPTIONAL).filter((k) => OPTIONAL[k].test(String(reason))) : []);
/** the first message. lean = only what no version ever refused; drop = the optional parts Google refused by name */
export function setupOf({ model, text, voice, lang, tools, search, handle, lean, vocab, noisy, drop }) {
  const no = (k) => !!(drop && drop.has(k)) || (!!lean && k !== 'voiceName'), speech = no('voiceName') ? {} : { voiceConfig: { prebuiltVoiceConfig: { voiceName: voice || 'Charon' } } }; if (lang && !no('languageCode')) speech.languageCode = lang;
  const fns = (tools || []).map((t) => { const { behavior, ...x } = t; return no('behavior') ? x : { ...x, behavior: behavior || 'BLOCKING' }; });          // blocking = he waits for the number instead of guessing one
  const list = []; if (fns.length) list.push({ functionDeclarations: fns }); if (search && !no('googleSearch')) list.push({ googleSearch: {} });
  const s = { model: 'models/' + model, generationConfig: { responseModalities: ['AUDIO'], ...(Object.keys(speech).length ? { speechConfig: speech } : {}) }, systemInstruction: { parts: [{ text }] }, inputAudioTranscription: vocab && vocab.length && !no('customVocabulary') ? { customVocabulary: vocab } : {}, outputAudioTranscription: {} };
  if (list.length) s.tools = list; if (!no('contextWindowCompression')) s.contextWindowCompression = { slidingWindow: {} }; if (!no('sessionResumption')) s.sessionResumption = handle ? { handle } : {};
  /* a pause is not the end of a sentence: Google's server would take 800 ms by itself; the page closes a whole sentence long before that, so Google's own clock is only for the ones that hang in the air. LOW = it closes a sentence less eagerly. noisy = this room is loud, only clear speech starts a turn */
  if (!no('realtimeInputConfig')) s.realtimeInputConfig = { automaticActivityDetection: { startOfSpeechSensitivity: noisy ? 'START_SENSITIVITY_LOW' : 'START_SENSITIVITY_HIGH', endOfSpeechSensitivity: 'END_SENSITIVITY_LOW', prefixPaddingMs: 300, silenceDurationMs: 1500 } };
  return { setup: s };
}

/* ------------------------------------------------------------------ bytes */
const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
export function toB64(pcm) {
  const u = new Uint8Array(pcm.buffer, pcm.byteOffset, pcm.byteLength); if (typeof btoa === 'function') { let s = ''; for (let i = 0; i < u.length; i += 8192) s += String.fromCharCode.apply(null, u.subarray(i, i + 8192)); return btoa(s); }
  let o = ''; for (let i = 0; i < u.length; i += 3) { const n = (u[i] << 16) | ((u[i + 1] || 0) << 8) | (u[i + 2] || 0); o += B64[n >> 18] + B64[(n >> 12) & 63] + (i + 1 < u.length ? B64[(n >> 6) & 63] : '=') + (i + 2 < u.length ? B64[n & 63] : '='); } return o;
}
export function fromB64(b) {
  let s; try { s = atob(String(b).replace(/-/g, '+').replace(/_/g, '/')); } catch (e) { return new Int16Array(0); }
  const n = s.length >> 1, o = new Int16Array(n); for (let i = 0; i < n; i++) o[i] = s.charCodeAt(i * 2) | (s.charCodeAt(i * 2 + 1) << 8); return o;
}
const secs = (t) => { const m = /([\d.]+)\s*(ms|s)?/.exec(String(t == null ? '' : typeof t === 'object' ? t.seconds || 0 : t)); return m ? +m[1] * (m[2] === 'ms' ? 1 : 1000) : 0; };
const arr = (x) => (Array.isArray(x) ? x : []), obj = (x) => (x && typeof x === 'object' ? x : {});

/** ONE socket: opens, says hello, waits for setupComplete, then hands over every message in order.  -> { send, close, ready: Promise<{ ok } | { ok: false, code, reason }> } */
export function link(D, url, first, { onmessage, onclose, wait = T.setup }) {
  let ws, up = false, over = false, tell; const ready = new Promise((r) => { tell = r; }), dec = new TextDecoder();
  const shut = (code, reason) => { if (over) return; over = true; D.cancel(t); try { ws.onopen = ws.onmessage = ws.onclose = ws.onerror = null; ws.close(1000); } catch (e) { /* closed */ } if (up) onclose(code, reason); else tell({ ok: false, code, reason }); };
  const t = D.later(() => shut(0, 'timeout'), wait);
  const read = (s) => { let m; try { m = JSON.parse(s); } catch (e) { return; } if (over || !m || typeof m !== 'object') return;
    if (!up && (m.setupComplete || m.setup_complete)) { up = true; D.cancel(t); tell({ ok: true }); } if (m.error) { shut(+m.error.code || 0, String(m.error.message || m.error.status || '')); return; } if (up) onmessage(m); };
  let line = null;                                                        // a browser that hands over Blobs: they are read one after the other, never out of order
  const take = (d) => { if (typeof d === 'string') return d; if (d instanceof ArrayBuffer || ArrayBuffer.isView(d)) return dec.decode(d); return null; };
  try { ws = D.open(url); } catch (e) { over = true; D.cancel(t); tell({ ok: false, code: 0, reason: 'open' }); return { send: () => false, close() {}, ready }; }
  try { ws.binaryType = 'arraybuffer'; } catch (e) { /* its own way */ }
  ws.onopen = () => { try { ws.send(JSON.stringify(first)); } catch (e) { shut(0, 'send'); } };
  ws.onmessage = (e) => { const s = take(e.data); if (s != null && !line) { read(s); return; } const p = s != null ? Promise.resolve(s) : e.data.text(); const me = (line = (line || Promise.resolve()).then(() => p).then(read, () => {}).then(() => { if (line === me) line = null; })); };
  ws.onerror = () => { /* the close says why */ };
  ws.onclose = (e) => shut(e.code || 1006, e.reason || '');
  return { ready, send(x) { if (over || !ws || ws.readyState !== 1) return false; try { ws.send(JSON.stringify(x)); return true; } catch (e) { return false; } }, close() { if (over) return; over = true; D.cancel(t); try { ws.onopen = ws.onmessage = ws.onclose = null; ws.close(1000); } catch (e) { /* closed */ } if (!up) tell({ ok: false, code: 1000, reason: 'stopped' }); } };
}
export const address = (key) => `${HOST}?key=${encodeURIComponent(key)}`;

/** opens a session model by model, without the optional fields where they are refused -> { ok, model, lean, L } | { ok: false, why, text }.  hooks(lean, model) -> link()'s options */
export async function dial(D, make, hooks, key, stopped = () => false) {
  if (!key) return { ok: false, why: 'no_key', text: WHY.no_key }; if (D.online && !D.online()) return { ok: false, why: 'offline', text: WHY.offline };
  const RANK = ['leaked', 'quota', 'down', 'field', 'slow', 'model'], rest = D.rests ? D.rests() : {}, now = D.now(), list = MODELS.filter((m) => !(rest[m] > now)); if (!list.length) return { ok: false, why: 'quota', text: WHY.quota };
  let last = null; const worse = (c) => { if (!last || RANK.indexOf(c.why) < RANK.indexOf(last.why)) last = c; };
  for (const model of list) {
    let lean = false, lines = 0; const drop = new Set();
    for (let tries = 0; tries < 9; tries++) {
      if (stopped()) return { ok: false, why: 'stopped', text: '' };
      const L = link(D, address(key), setupOf({ ...make(lean), model, lean, drop }), { wait: last ? T.setup2 : T.setup, ...hooks(lean, model) }), r = await L.ready; if (r.ok) { if (stopped()) { L.close(); return { ok: false, why: 'stopped', text: '' }; } return { ok: true, model, lean, drop: [...drop], L }; } if (r.reason === 'stopped') return { ok: false, why: 'stopped', text: '' };
      let c = r.reason === 'timeout' ? { why: 'slow', again: 'model' } : readClose(r.code, r.reason); c.said = r.reason === 'timeout' ? '' : quote(r.reason);
      if (c.why === 'handle') { if (make(lean).handle && !drop.has('sessionResumption')) return { ok: false, why: 'handle', text: '' }; c = { ...c, why: 'field', again: 'lean' }; }
      if (c.again === 'lean') { const n = named(r.reason).filter((k) => !drop.has(k)); if (n.length) { n.forEach((k) => drop.add(k)); continue; } if (!lean) { lean = true; continue; } if (!drop.has('voiceName')) { drop.add('voiceName'); continue; } }          // the refused part first, then every optional one, then the voice itself
      if (c.again === 'line') { if (D.online && !D.online()) return { ok: false, why: 'offline', text: WHY.offline }; if (!lines++) { await new Promise((ok) => D.later(ok, 400)); continue; } return { ok: false, why: 'lost', text: WHY.lost }; }
      if (c.why === 'quota' && D.rest) D.rest(model, !!c.day); worse(c);
      if (c.again === 'model' || c.again === 'lean') break;
      return { ok: false, why: c.why, text: WHY[c.why] || WHY.lost, said: c.said };
    }
  }
  last = last || { why: 'model' }; return { ok: false, why: last.why, said: last.said || '', text: last.why === 'field' && last.said ? `Google refused to open the talk and said: "${last.said}"` : WHY[last.why] || WHY.model };
}
const hooks0 = { onmessage() {}, onclose() {} };
/** does this key really open a talk? Opens one with the very same first message as the real talk (nothing private is in it), waits for Google's yes, closes it. Nothing of his is sent */
export async function probe(D, key) { const t = D.now(), full = D.setup ? D.setup({ mode: 'talk', thread: [] }) : { text: 'Say nothing.' }, r = await dial(D, () => full, () => hooks0, key); if (r.L) r.L.close(); return r.ok ? { ok: true, model: r.model, ms: D.now() - t } : { ok: false, why: r.why, text: r.text, said: r.said || '' }; }
/** one line in one voice, to hear it before he picks it -> Int16Array | { ok: false, text } */
export async function taste(D, key, { voice, lang, line }) {
  let done; const parts = [], end = new Promise((r) => { done = r; }), r = await dial(D, () => ({ text: `You read lines aloud. Read exactly the line you are given, calmly, and say nothing else.`, voice, lang }), () => ({ onmessage(m) { const c = obj(m.serverContent); arr(obj(c.modelTurn).parts).forEach((p) => { if (p.inlineData && p.inlineData.data) parts.push(fromB64(p.inlineData.data)); }); if (c.turnComplete) done(); }, onclose: () => done() }), key);
  if (!r.ok) return r; r.L.send({ clientContent: { turns: [{ role: 'user', parts: [{ text: `Read this line: ${line}` }] }], turnComplete: true } }); const t = D.later(done, 15000); await end; D.cancel(t); r.L.close();
  const n = parts.reduce((s, p) => s + p.length, 0); if (!n) return { ok: false, why: 'slow', text: WHY.slow }; const all = new Int16Array(n); let i = 0; for (const p of parts) { all.set(p, i); i += p.length; } return all;
}

/** several short lines in one voice, one session for all of them (the "mm-hm" and the few words while a tool works). -> [Int16Array | null], in order */
export async function lines(D, key, { voice, lang, list, signal }) {
  let parts = [], dead = false, done = () => {}; const out = [], r = await dial(D, () => ({ text: 'You read lines aloud. Each message is one short line: say exactly those words, calmly, the way a person says them in passing, and nothing else.', voice, lang }), () => ({ onmessage(m) { const c = obj(m.serverContent); arr(obj(c.modelTurn).parts).forEach((p) => { if (p.inlineData && p.inlineData.data) parts.push(fromB64(p.inlineData.data)); }); if (c.turnComplete) done(true); }, onclose: () => { dead = true; done(false); } }), key, () => !!(signal && signal.aborted)); if (!r.ok) return out; if (signal) signal.addEventListener('abort', () => { dead = true; r.L.close(); done(false); });
  for (const line of list) { if (dead) break; parts = []; const end = new Promise((ok) => { done = ok; }), t = D.later(() => done(false), 7000); r.L.send({ clientContent: { turns: [{ role: 'user', parts: [{ text: line }] }], turnComplete: true } }); const ok = await end; D.cancel(t); if (!ok) break; const n = parts.reduce((s, p) => s + p.length, 0), all = new Int16Array(n); let i = 0; for (const p of parts) { all.set(p, i); i += p.length; } out.push(n ? all : null); }
  r.L.close(); return out;
}

/* ------------------------------------------------------------------ his voice in the room: loud enough, long enough. For the reactor and for stopping JARVIS at once; Google decides whether it was really a cut.
 * out = JARVIS is sounding: what of him comes back through the microphone is learned (leak) and only something clearly louder counts */
/* A LOUD ROOM (2027-01-01, "I talk and it won't send or it keeps going"): the room was learned only while nobody talked, so a fan, a car or a television counted as him for ever. Now the room = the quietest moment of the last
 * second and a half, also while he talks, and a voice must be near HIS loudness (a third of it) while he talks and for five seconds after. lull = ms since his last piece of voice */
export function ear() {
  let floor = 0.003, on = 0, off = 0, talking = false, leak = 0, outMs = 0, top = 0, his = 0, since = 1e9, lull = 1e9, skip = 0, skipMs = 0; const low = [];
  return { feed(v, ms, out) {
    outMs = out ? outMs + ms : 0; since += ms; if (skipMs > 0) skipMs -= ms; else skip = 0; if (!out) { low.push(v); if (low.length * ms > 1600) low.shift(); if (low.length * ms > 600) floor = Math.min(...low); }
    const up = v > Math.max(out ? 0.012 : 0.006, floor * (floor > 0.01 ? 1.7 : 3), talking || out || since < 5000 ? his * 0.32 : 0, out ? leak * 1.8 : 0, out && outMs < 250 ? 0.05 : 0, skip);
    if (out && !talking && !up) leak = Math.max(v, leak * 0.995); if (talking) top = Math.max(top, v); else top = 0; if (talking && up) his += (v - his) * (v > his ? 0.3 : 0.006);
    if (up) { on += ms; off = 0; } else { off += ms; if (off > 160) on = 0; } lull = talking && up ? 0 : lull + ms;
    if (!talking && on >= 160) { talking = true; lull = 0; if (since > 5000) his = v; return 'start'; } if (talking && off >= 500) { talking = false; on = 0; since = 0; return 'end'; } return '';
  }, get on() { return talking; }, get off() { return off; }, get lull() { return lull; }, /** something is starting this very moment: maybe he goes on */ get rising() { return !talking && on > 0; }, get room() { return floor; }, /** six seconds of sound and not one word: a beep, a keyboard, a song. That loud is the room for a while */ machine() { skip = Math.max(top, his) * 1.05; skipMs = 20000; his = 0; talking = false; on = off = 0; }, words() { skip = skipMs = 0; }, get skipping() { return skip > 0; }, /** his finger said "quiet": what sounded before it was not a turn of his */ over() { talking = false; on = off = 0; }, /** it was not him: that loud is JARVIS himself or the room */ wrong() { leak = Math.min(0.2, Math.max(leak, top * 0.8)); talking = false; on = off = 0; } };
}

/* ------------------------------------------------------------------ the talk */
export function createLive(D) {
  let L = null, gen = 0, state = 'off', mode = 'talk', handle = '', model = '', opening = false, retry = 0, goT = 0, moving = false;
  let you = null, me = null, lastMe = '', busy = false, hush = false, quiet = false, cutAt = -1e9, voiceAt = -1e9, voiceOver = -1e9, soundAt = -1e9, firstAt = 0, ducked = 0, settleT = 0, thinkT = 0;
  let saidOf = null, tape = [], again_ = false; let genOver = false, cutText = '', cutLeft = 0, noiseT = 0, noises = 0, noisy = false, heardAt = -1e9; let openAt = 0, sentTextAt = -1e9, fillT = 0, filled = '', fillAt = -1e9, echoTill = 0, fillOf = null, fills = 0, closedAt = -1e9, doneAt = 0, soundFrom = 0; const quick = []; let hailAt = 0, ansAt = -1e9, gotAt = -1e9, clip = [], clipMs = 0, kept = null, muted = false, gate = 0, sureT = 0, api = null, sentAt = 0, aliveT = 0, firm = false, firmT = 0, humAt = -1e9, waitS = 0, muteAt = 0, parked = false, frameAt = -1e9, hold = [], held = 0, notes = [], E = ear(); const calls = new Map(), thread = [];
  const emit = (type, d) => { try { D.on(type, d || {}); } catch (e) { /* the page's own business */ } };
  const set = (s) => { if (s === state) return; state = s; D.cancel(thinkT); if (s === 'thinking') thinkT = D.later(wonder, T.think); emit('state', { state: s }); };
  const wonder = () => { if (state !== 'thinking') return; if (calls.size) { thinkT = D.later(wonder, T.think); return; } busy = false; set('listening'); };          // Google chose to say nothing: back to listening
  const send = (x) => { const ok = !!L && L.send(x); if (ok) sentAt = D.now(); return ok; };
  const left = () => { try { return D.player.left(); } catch (e) { return 0; } };
  const playing = () => left() > 0 || D.now() - soundAt < 60;

  /* ---- his turn and JARVIS's turn */
  const remember = (who, text) => { const t = String(text || '').trim(); if (!t) return null; const x = { who, text: t.slice(0, 600) }; thread.push(x); while (thread.length > 24) thread.shift(); return x; };
  function closeYou() { if (!you || you.done) return; you.done = true; you.shut = D.now(); emit('words', { who: 'you', text: you.text.trim(), done: true }); you.kept = remember('you', you.text); }
  function closeMe(cut) { if (!me) return; const x = me; me = null; lastMe = x.text.trim(); if (lastMe) { emit('words', { who: 'jarvis', text: lastMe, done: true, cut: !!cut }); remember('jarvis', lastMe); if (x.pcm.length && !hush) { tape.push({ at: x.at, text: lastMe, pcm: x.pcm, you: x.you }); while (tape.length > 3) tape.shift(); } } }
  function hear(text, sure) {
    if (!text) return; heardAt = D.now(); E.words();            // Google's words for him may arrive after JARVIS already started to answer: then they still belong to the question
    if (!you || D.now() - you.last > 4000 || (you.done && (voiceAt > you.shut || D.now() - you.last > (me ? 3000 : 1500)))) { you = { text: '', maybe: '', at: D.now(), last: 0, done: false, over: playing() || D.now() - soundAt < 500 }; if (again_ && !(' ' + bare(lastMe) + ' ').includes(' ' + bare(text) + ' ')) stopSound(); }
    you.last = D.now(); if (sure) { if (you.told) you.addAt = you.last; you.text += text; you.maybe = ''; } else you.maybe = text; const all = (you.text + (you.maybe ? ' ' + you.maybe : '')).replace(/\s+/g, ' ').trim();
    if (state === 'listening') set('hearing'); if (you.kept) you.kept.text = you.text.trim().slice(0, 600); emit('words', { who: 'you', text: all, done: you.done, sure: you.text.trim() }); if (sure) { D.cancel(settleT); const y = you; settleT = D.later(() => settled(y), T.settle); }
  }
  /** he finished a sentence. echo = it may be JARVIS's own voice that came back through the microphone: such words never count as his yes */
  function settled(y, force) {
    if (!force && E.on && D.now() - y.last < 1500) { settleT = D.later(() => settled(y), 250); return; } const t = y.text.replace(/\s+/g, ' ').trim(); if (!t || y.told === t) return; const more = y.told && t.startsWith(y.told) ? y.told : ''; y.told = t;
    const echo = echoOf(y, t);
    saidOf = y; emit('said', { text: t, echo, before: more }); saidOf = null;
  }
  const echoOf = (y, t) => { const mine = ' ' + bare(lastMe + ' ' + (me ? me.text : '') + ' ' + filled) + ' ', w = bare(t).split(' ').filter(Boolean); return !!y && w.length > 0 && (y.over && w.every((x) => mine.includes(' ' + x + ' ')) || w.length > 1 && D.now() - fillAt < 3000 && ` ${bare(filled)} `.includes(` ${w.join(' ')} `)); };          // a filler is so short that its echo is often written down after it ended
  function stopSound() { again_ = false; firm = false; D.cancel(firmT); D.player.clear(); soundAt = -1e9; if (ducked) { ducked = 0; D.player.gain(1); } }

  /* ---- what Google sends */
  function onmessage(m, g) {
    if (g !== gen) return; gotAt = D.now(); const c = m.serverContent || m.server_content;
    if (c) {
      if (c.interrupted) { cutText = me ? me.text.trim() : ''; cutLeft = left(); const mid = cutLeft > 700 || (busy && !genOver); stopSound(); cutAt = D.now(); busy = false; hush = false; closeMe(true); D.cancel(noiseT); if (mid && cutText && mode === 'talk' && !quiet) noiseT = D.later(noise, T.noise); emit('cut'); if (state === 'speaking') set(E.on ? 'hearing' : 'listening'); }
      const it = c.inputTranscription || c.input_transcription, im = c.interimInputTranscription, ot = c.outputTranscription || c.output_transcription;
      if (im && im.text) hear(im.text, false); if (it && it.text) hear(it.text, true);
      const parts = arr(obj(c.modelTurn || c.model_turn).parts), words = ot && typeof ot.text === 'string' ? ot.text : '';
      if (c.generationComplete || c.generation_complete) genOver = true;
      if (gagged() && (parts.length || words)) { busy = true; if (c.turnComplete || c.turn_complete) { busy = false; genOver = true; if (!playing() && !calls.size) rest(); flush(); } return; }
      if (parts.length || words) { busy = true; if (!me) genOver = false; if (!me) { closeYou(); if (again_) stopSound(); me = { text: '', at: D.now(), pcm: [], n: 0, you }; } }
      if (words && me) { me.text += words; guard(); if (me && !quiet) emit('words', { who: 'jarvis', text: me.text.trim(), done: false }); }
      for (const p of parts) { const a = p && (p.inlineData || p.inline_data); if (!a || !a.data) continue; ansAt = D.now(); if (hush || quiet) continue; const pcm = fromB64(a.data); if (pcm.length <= 2 && !pcm.some(Boolean)) continue; if (!firstAt) firstAt = D.now(); if (doneAt) { quick.push(D.now() - doneAt); while (quick.length > 20) quick.shift(); emit('quick', { ms: D.now() - doneAt, filled: fillOf === you && !!you, early: closedAt >= doneAt }); doneAt = 0; } D.cancel(fillT); soundAt = D.now(); if (me && me.n < 24000 * 240) { me.pcm.push(pcm.slice()); me.n += pcm.length; } D.player.play(pcm); set('speaking'); }
      if (c.turnComplete || c.turn_complete) { const more = (c.interactionStatus || c.interaction_status) === 'IN_PROGRESS'; busy = more; hush = false; genOver = true; if (!c.interrupted && me) noises = 0; closeYou(); closeMe(); if (!playing() && !calls.size) { if (more) set('thinking'); else rest(); } flush(); if (goT && !playing()) move(); }          // IN_PROGRESS = he said "one moment" and is still at it
      else if ((c.waitingForInput || c.waiting_for_input) && !me && !calls.size) { busy = false; rest(); }          // Google thinks he is only pausing: the page goes on listening
    }
    const tc = m.toolCall || m.tool_call; if (tc) { ansAt = D.now(); arr(tc.functionCalls || tc.function_calls).forEach(call); }
    const tx = m.toolCallCancellation || m.tool_call_cancellation; if (tx) arr(tx.ids).forEach((id) => { const k = calls.get(id); if (k) { k.off = true; k.stop.abort(); calls.delete(id); } });
    const su = m.sessionResumptionUpdate || m.session_resumption_update; if (su) { if (su.resumable && (su.newHandle || su.new_handle)) handle = su.newHandle || su.new_handle; else if (su.resumable === false) { /* the last good one stays */ } }
    const ga = m.goAway || m.go_away; if (ga) { const ms = Math.max(0, secs(ga.timeLeft || ga.time_left) - 2000); D.cancel(goT); goT = D.later(move, ms) || 1; if (!busy && !playing() && !E.on && !calls.size) move(); }
  }
  /** something cut JARVIS off and no word of his came: a cough, a door, a car. He goes on where he was; in a loud room the line is opened again with an ear that is harder to wake */
  function noise() {
    if (state === 'off' || !L || opening || muted || busy || me || calls.size || heardAt >= cutAt || quiet) return; if (E.on) { noiseT = D.later(noise, 800); return; } if (++noises > 2) return; if (noises === 2 && !noisy) { noisy = true; goT = goT || 1; }
    note(`That was only a noise, he said nothing. Go on from where you were cut off, without mentioning it. You were saying: "${cutText.slice(-240)}"`, true);
  }
  const gagged = () => !!(you && you.gag);
  /** the last answer that was one: not the "louder it is" after a word about the voice */
  const lastAnswer = () => tape.filter((x) => !(x.you && x.you.aside)).pop() || null;
  const rest = () => { if (state !== 'off' && state !== 'opening') set(E.on ? 'hearing' : 'listening'); };
  /** an answer that would put his hands on a trade never leaves the speaker: the words arrive with the sound, and most of the sound is still waiting */
  function guard() {
    if (!D.clean || hush) return; const t = me.text, k = D.clean(t); if (k === t) return; hush = true; stopSound(); me.text = k; emit('line', { text: k, why: 'guard' });
    note('The page stopped your last sentence: you never tell him to place, arm, size or close anything. Say only: "That one is yours to decide, sir. Ask Claude for the next click."', true);
  }
  function call(f) {
    if (!f || !f.name) return; const id = f.id || 'c' + Math.random().toString(36).slice(2), g = gen, k = { off: false, name: f.name, stop: new AbortController() }; let late = false; calls.set(id, k); if (!again_) { set('thinking'); if (!fills) wait_(T.fillCall); }
    const answer = (response) => { calls.delete(id); if (k.off) return; if (late || g !== gen) { note(`The answer to your earlier ${f.name} call: ${JSON.stringify(response).slice(0, 1800)}`, true); return; } send({ toolResponse: { functionResponses: [{ id: f.id, name: f.name, response: fillOf && fillOf === you && filled ? { ...response, already_said: `He heard "${filled}" from you while this ran: go straight to the answer.` } : response }] } }); if (!calls.size && state === 'thinking') set('thinking'); };
    const slow = D.later(() => { if (k.off || !calls.has(id)) return; send({ toolResponse: { functionResponses: [{ id: f.id, name: f.name, response: { still_working: true, tell_him: f.name === 'hand_over' ? 'It runs. Say so in three words if you have not yet, and go on talking with him. The result comes to you by itself; do not guess it.' : 'It takes a moment longer. You get the answer by itself; do not guess it.' } }] } }); late = true; }, f.name === 'hand_over' ? T.hand : T.tool);
    Promise.resolve().then(() => D.tool(f.name, obj(f.args), { id, signal: k.stop.signal, get said() { const t = you ? you.text.replace(/\s+/g, ' ').trim() : ''; return t && echoOf(you, t) ? '' : t; } })).then((r) => r, () => ({ error: 'That did not work here. Say so plainly.' })).then((r) => { D.cancel(slow); answer(obj(r)); });
  }
  /** words for the model that are not his: what happened on the page. They wait until he and JARVIS are done talking */
  function note(text, speak) { notes.push({ text: `[From the page, not from him] ${text}`, speak: !!speak }); if (speak && parked && !muted) unpark(); D.later(flush, 30); }
  function flush() { if (!notes.length || !L || opening || busy || E.on && D.now() - voiceAt < 3000) { if (notes.length && L) D.later(flush, 400); return; } const all = notes.splice(0), speak = all.some((n) => n.speak); if (send({ clientContent: { turns: [{ role: 'user', parts: [{ text: all.map((n) => n.text).join('\n') }] }], turnComplete: speak } })) { if (speak) { if (you) you.gag = false; busy = true; set('thinking'); } } else notes = all.concat(notes); }

  /* ---- what goes out */
  /** 16 kHz sound from the microphone, 20 to 40 ms at a time; v = how loud it was (0..1) */
  function audio(pcm, v) {
    if (muted || state === 'off') return; const ms = pcm.length / 16, now = D.now(), turn = E.feed(v || 0, ms, playing() && !firm);
    if (turn === 'start') { voiceAt = now; fills = 0; if (now > hailAt + 60) hailed(); D.cancel(fillT); if (state === 'speaking' && !quiet) { ducked = now; D.player.gain(0.22); } else if (state === 'listening') set('hearing'); }
    if (!firm && hollow()) { E.machine(); if (state === 'hearing') set('listening'); }          // a beep, a machine, a song: six seconds of sound and not one word. The page does not pretend to hear him
    if (E.on && ducked && !firm && now - ducked >= T.firm && playing() && !quiet && D.player.hold) { firm = true; D.player.hold(true); if (state === 'speaking') set('hearing'); }
    if (turn === 'end' && firm) { D.cancel(firmT); const v = voiceAt; firmT = D.later(() => loosen(v), 1100); }
    if (D.hum && E.on && !playing() && mode === 'talk' && !quiet && !busy && !calls.size && now - voiceAt > T.hum.after && E.off >= T.hum.dip && E.off < T.hum.dip + 120 && now - Math.max(humAt, cutAt) > T.hum.gap) { humAt = now; D.hum(); }          // a breath in a long thought: "mm-hm"
    if (turn === 'end') { voiceOver = now; if (closedAt < voiceAt) doneAt = now - E.off; if (state === 'hearing' && !(you && you.last >= voiceAt) && now - voiceAt - E.off < 700) set('listening'); else if (state === 'hearing') { wait_(T.fill - sinceWord()); set('thinking'); const v = voiceAt; D.later(() => { if (state === 'thinking' && !busy && !calls.size && voiceAt === v && !(you && you.last >= v)) set('listening'); }, 2500); } } if (ducked && !E.on && now - ducked > 600) { ducked = 0; D.player.gain(1); }          // he only coughed: JARVIS goes on at his normal loudness
    clip.push(pcm); clipMs += ms; while (clipMs > (E.on || you && !you.done && you.text ? 30000 : 700) && clip.length > 1) clipMs -= clip.shift().length / 16; early(now); if (!L || opening) { if (turn === 'start') hold.slice(-12).forEach((x) => { x.own = false; }); hold.push({ pcm, own: !E.on && now < echoTill }); held += ms; while (held > (parked && !opening ? 900 : T.hold) && hold.length > 1) held -= hold.shift().pcm.length / 16; if (parked && !opening && turn === 'start') unpark(); return; }          // the first words, or a reconnect: kept a few seconds, then sent
    if (now < echoTill) { if (!E.on) { lag.push(pcm); if (lag.length > 5) voice(new Int16Array(lag.shift().length)); return; } echoTill = 0; lag.splice(0).forEach(voice); }
    if (gate) { if (now < gate && state === 'thinking') return; gate = 0; }
    if ((E.room > 0.008 || noises > 0) && !E.skipping && mode === 'talk' && !quiet) { if (E.on) { lag.splice(0).forEach(voice); voice(pcm); return; } lag.push(pcm); if (lag.length > 9) voice(new Int16Array(lag.shift().length)); return; }          // a third of a second is kept back: his first word is whole
    voice(pcm);
  }
  /** a short line of his own (the first word, a filler) sounds and his speaker stands next to the microphone: Google gets silence, not the echo. The moment he talks over it, the last fifth of a second goes out too */
  const lag = [], voice = (pcm) => send({ realtimeInput: { audio: { data: toB64(pcm), mimeType: 'audio/pcm;rate=16000' } } });
  /** HIS TURN IS OVER. Three clocks, the first one ends it: he is silent (a third of a second after a whole sentence, longer after one that hangs in the air); the room is too loud to tell, but no new word came for
   *  some seconds; his finger (commit). Google's own clock runs beside them. "The stream ended, answer" closes the turn; the next sound opens it again by itself, so nothing he adds is lost */
  /** the greeting was asked for and does not come: he is not kept waiting for it. He talks, or three seconds are over = the line is his */
  function hailed(late) { if (!hailAt) return; if (me || playing() || calls.size || D.now() - hailAt > 3500 || closedAt > hailAt) { hailAt = 0; return; } if (late && E.on) return; hailAt = 0; busy = false; if (state === 'thinking') set(E.on ? 'hearing' : 'listening'); }
  const hollow = () => E.on && D.now() - voiceAt > 6000 && heardAt < voiceAt;
  let clockOn = false; const tellClock = (ms) => { if (!!ms === clockOn) return; clockOn = !!ms; emit('clock', { ms: Math.round(ms) }); };
  const whole = () => (you ? (you.text + (you.maybe ? ' ' + you.maybe : '')).replace(/\s+/g, ' ').trim() : '');
  function early(now) {
    const t = !you || you.done || you.shutBy === voiceAt || !L || opening || quiet || mode !== 'talk' || firm || playing() || busy || calls.size || you.last < voiceAt - 400 ? '' : whole(); if (!t) { tellClock(0); return; }
    const wait = patience(t, T.fast), noticed = voiceAt > you.at - 6000, still = noticed ? E.lull : now - you.last - 400; if (still < 160 || (E.rising && still < 1400)) { tellClock(0); if (now - you.last < patience(t, T.stuck)) return; } else if (still < wait) { if (wait > 600) tellClock(wait - still); return; } shutTurn(now, Math.min(still, 2500));
  }
  function shutTurn(now, ago) {
    if (!send({ realtimeInput: { audioStreamEnd: true } })) return false; tellClock(0); if (you) you.shutBy = voiceAt; closedAt = now; doneAt = now - ago; if (state === 'hearing') set('thinking'); wait_(T.fill - sinceWord());
    const y = you, g = gen; D.cancel(sureT); sureT = D.later(() => sure(y, g, false, now), T.deaf + 1600); return true;
  }
  /** a question in writing always gets an answer. Six seconds of nothing = the line is open but dead (he walked out of the Wi-Fi): a new one, and the question goes along */
  function dead(t) { const at = D.now(), g = gen; D.later(() => { if (g !== gen || !L || opening || state === 'off' || gotAt >= at) return; const o = L; L = null; gen++; o.close(); busy = false; if (t) you = { text: t, maybe: '', at, last: D.now(), done: true, over: false, fresh: true }; else emit('line', { text: 'I lost the line. Say that again.', why: 'line' }); again('lost', WHY.lost); }, 6000); }
  /** the turn was closed and Google says nothing at all: his words go once more, as text. That always gets an answer. by = his own finger: then also when Google chose to be silent */
  function sure(y, g, by, from) {
    if (ansAt >= from) { if (g === gen) kept = null; return; }          // he was answered already, and the answer was short enough to be over: never ask twice
    if (g !== gen || state === 'off' || me || busy || calls.size || playing() || quiet || muted && !by || y !== you || !y || y.again || (by ? state === 'speaking' : state !== 'thinking')) return; if (!by && E.on && E.lull < 300) return;
    const t = whole(), snd = kept; kept = null; gate = 0; if (!t) { if (by) { if (snd && send({ clientContent: { turns: [{ role: 'user', parts: [{ inlineData: { mimeType: 'audio/pcm;rate=16000', data: toB64(snd) } }] }], turnComplete: true } })) { y.again = true; busy = true; set('thinking'); dead(''); } else { emit('line', { text: 'I did not catch a word. Say it again.', why: 'nothing' }); set('listening'); } } return; } if (!by && ending(t) === 'open') return; y.again = true; closeYou(); if (send({ clientContent: { turns: [{ role: 'user', parts: [{ text: t }] }], turnComplete: true } })) { busy = true; set('thinking'); dead(t); }
  }
  /** SEND, by his own hand: whatever the room does, what he said until now is the question. Until JARVIS answers nothing more goes out, so a television cannot open the turn again. -> was there a turn to send */
  function commit() {
    if (state === 'off' || state === 'opening' || muted) return false; if (playing() || state === 'speaking') { api.cut(); return true; } if (!L || opening) return false; const now = D.now(); if (state === 'thinking' && (busy || calls.size)) return true;
    const spokeNow = now - voiceAt < 30000 && voiceAt > doneAt - 1 && voiceAt > soundAt; let n = 0; for (const c of clip) n += c.length; kept = null; if (spokeNow && n > 6400) { kept = new Int16Array(n); let i = 0; for (const c of clip) { kept.set(c, i); i += c.length; } } clip = []; clipMs = 0;
    shutTurn(now, 0); gate = now + 7000; set('thinking'); const y = you && !you.done ? you : (you = { text: '', maybe: '', at: now, last: now, done: false, over: false }), g = gen; D.cancel(sureT); sureT = D.later(() => sure(y, g, true, now), whole() ? T.deaf : T.deaf + 1200); return true;
  }
  /** nobody likes to talk into a hole: no sound from Google within a second of his last word, and a tool or a search is still working = a few words in the same voice, never twice the same */
  const wait_ = (ms) => { D.cancel(fillT); if (D.filler && mode === 'talk' && !quiet) fillT = D.later(fill, Math.max(20, ms)); }, sinceWord = () => (doneAt ? D.now() - doneAt : 0);
  function fill() {
    if (state !== 'thinking' || quiet || muted || opening || !L || me || playing() || gagged() || again_ || fills > 1) return; if (E.on && E.off < 300) { wait_(300); return; }
    const k = [...calls.values()].pop(); if (!k && !(you && you.last >= voiceAt - 400 && ending(you.text) === 'done')) return;          // a cough or a thought that hangs in the air is no question: silence is right there
    const f = D.filler({ said: you ? you.text.trim() : '', tool: k ? k.name : '', nth: fills }); if (!f || !f.pcm) return;
    fills++; filled = f.text; fillAt = D.now(); fillOf = you; closeYou(); soundAt = D.now(); echoTill = soundAt + f.pcm.length / 24 + 250; D.player.play(f.pcm.slice()); emit('filler', { text: f.text }); wait_(T.fill2);
  }
  /** he made JARVIS stop and then nothing came of it (a cough, the room, JARVIS's own echo): he goes on in the middle of the word where he stopped */
  function loosen(v) { if (!firm || state === 'off') return; if (E.on) { firmT = D.later(() => loosen(v), 500); return; } if (you && you.last >= v && !nod(you.text + ' ' + you.maybe)) { stopSound(); return; } firm = false; if (!(you && you.last >= v)) E.wrong(); ducked = 0; D.player.gain(1); D.player.hold(false); if (playing()) set('speaking'); else rest(); }
  function unpark() { if (!parked || state === 'off') return; parked = false; emit('rest', { on: false }); connect(false).then((r) => { if (!r.ok && r.why !== 'stopped') again(r.why, r.text); }); }
  /** what was kept goes out; while JARVIS's own first word sounded and he was silent, silence goes instead of its echo */
  function pour() { const l = hold; hold = []; held = 0; for (const { pcm, own } of l) send({ realtimeInput: { audio: { data: toB64(own ? new Int16Array(pcm.length) : pcm), mimeType: 'audio/pcm;rate=16000' } } }); }
  function frame(b64) { const now = D.now(); if (!L || opening || now - frameAt < T.frame) return false; if (!send({ realtimeInput: { video: { data: b64, mimeType: 'image/jpeg' } } })) return false; frameAt = now; return true; }
  function type(text) { const t = String(text || '').trim(); if (!t) return false; if (parked && !muted || opening && state !== 'opening') { unpark(); const on = (k) => { if (state === 'off') return; if (L && !opening) type(t); else if (k < 60) D.later(() => on(k + 1), 150); }; on(0); return true; } if (!L) return false; sentTextAt = D.now(); D.cancel(noiseT); stopSound(); closeMe(true); you = { text: t, maybe: '', at: D.now(), last: D.now(), done: false, over: false }; closeYou(); if (!send({ clientContent: { turns: [{ role: 'user', parts: [{ text: t }] }], turnComplete: true } })) return false; busy = true; set('thinking'); saidOf = you; emit('said', { text: t, echo: false, typed: true, before: '' }); saidOf = null; return true; }
  function mute(on) {
    if (muted === !!on) return; muted = !!on; if (muted) { muteAt = D.now(); E = ear(); hold = []; held = 0; send({ realtimeInput: { audioStreamEnd: true } }); if (state === 'hearing') set('thinking'); } else if (parked) { parked = false; emit('rest', { on: false }); connect(false).then((r) => { if (!r.ok) end(r.why, r.text); }); }
    emit('mute', { on: muted });
  }
  /** Google hangs up after two minutes without a word from this side. Short silence keeps the line; after a few muted minutes it is closed cleanly and comes back by itself */
  const HUSH = new Int16Array(640);
  /** nobody has said a word for two and a half minutes: the room does not belong to Google. The line is closed, the ear on this device stays; his first loud word opens it again and is not lost */
  function park() { parked = true; gen++; D.cancel(goT); goT = 0; hold = []; held = 0; const old = L; L = null; if (old) old.close(); }
  function keep() {
    aliveT = D.later(keep, 5000); if (!L || opening) return; if (muted && D.now() - muteAt > T.park) { park(); return; } if (!muted && !busy && !calls.size && !playing() && !E.on && !quiet && !notes.length && D.now() - Math.max(voiceAt, voiceOver, soundAt, openAt, sentTextAt) > T.rest) { park(); emit('rest', { on: true }); return; }
    if (D.now() - sentAt > T.alive) { send({ realtimeInput: { audio: { data: toB64(HUSH), mimeType: 'audio/pcm;rate=16000' } } }); if (muted) send({ realtimeInput: { audioStreamEnd: true } }); }
  }

  /* ---- the line itself */
  async function connect(fresh) {
    const g = ++gen; opening = true; busy = false; if (fresh) handle = ''; const old = L; L = null; if (old) old.close(); D.cancel(goT); goT = 0;
    const open = (h) => { const cfg = D.setup({ mode, thread: h ? [] : thread.slice(-12) }); return dial(D, () => ({ ...cfg, handle: h, noisy }), () => ({ onmessage: (m) => onmessage(m, g), onclose: (code, reason) => lost(code, reason, g) }), D.key(), () => g !== gen); };
    let r = await open(handle); if (!r.ok && handle && /handle|field|model|lost|down|slow/.test(r.why) && g === gen) { handle = ''; r = await open(''); }          // an old thread Google no longer knows: a new one that is told what was said
    if (g !== gen) { if (r.L) r.L.close(); return { ok: false, why: 'stopped', text: '' }; } opening = false; if (!r.ok) return r; L = r.L; model = r.model; sentAt = openAt = D.now(); pour(); if (parked) parked = false; if (muted) send({ realtimeInput: { audioStreamEnd: true } }); D.later(flush, 0); return { ok: true, model };
  }
  /** Google announced the end of this socket: the next one takes over between two sentences, he hears nothing of it */
  async function move() { if (!goT || moving || state === 'off') return; moving = true; D.cancel(goT); goT = 0; const r = await connect(false); moving = false; if (!r.ok && r.why !== 'stopped') again(r.why, r.text); else if (r.ok) emit('back', { silent: true }); }
  /** he can do more than when the line opened (the page's own tools woke up a few seconds later): the same thread on a new line that knows them, in a quiet moment */
  function renew() { if (state !== 'listening' || !L || opening || moving || parked || muted || goT || busy || me || calls.size || playing() || (E.on && !hollow())) return false; goT = D.later(move, 1); return true; }
  function lost(code, reason, g) { if (g !== gen || state === 'off') return; const c = readClose(code, reason); L = null; if (/^(key|fresh|leaked|scope|project|place|busy)$/.test(c.why)) { end(c.why, WHY[c.why]); return; } if (c.why === 'quota') { if (D.rest) D.rest(model, !!c.day); handle = ''; } again('lost', WHY.lost); }
  async function again(why, text) {
    if (state === 'off') return; const q = you && you.text.trim() && !me && !playing() && !you.carried && D.now() - you.last < 20000 && (you.fresh || !(thread.length && thread[thread.length - 1].who === 'jarvis' && you.done)) ? you : null; busy = false; closeMe(true); opening = true; const g = ++gen;
    if (D.online && !D.online()) { if (!waitS) waitS = D.now(); if (D.now() - waitS > T.signal) { end('offline', WHY.offline); return; } emit('line', { text: 'No signal. I go on when it is back.', why: 'line', wait: true }); for (let t0 = waitS; !D.online() && D.now() - t0 < T.signal;) { await new Promise((ok) => D.later(ok, 300)); if (g !== gen || state === 'off') return; } if (!D.online()) { end('offline', WHY.offline); return; } retry = 0; why = 'lost'; } waitS = 0; if (retry >= T.back.length || /^(key|fresh|leaked|scope|project|place|busy|no_key|quota|model|field)$/.test(why)) { end(why, text); return; } if (retry) emit('line', { text: 'One moment, the line dropped.', why: 'line' });
    await new Promise((ok) => D.later(ok, T.back[retry++])); if (g !== gen || state === 'off') return; const r = await connect(false); if (r.ok) { D.later(() => { if (state !== 'off') retry = 0; }, 20000); emit('back', { silent: retry < 2 }); rest(); if (q) { q.carried = true; closeYou(); busy = send({ clientContent: { turns: [{ role: 'user', parts: [{ text: q.text.trim() }] }], turnComplete: true } }); if (busy) set('thinking'); } } else if (r.why !== 'stopped') again(r.why, r.text);
  }
  function end(why, text) { if (state === 'off') return; gen++; const old = L; L = null; if (old) old.close(); for (const k of calls.values()) { k.off = true; k.stop.abort(); } calls.clear(); [goT, settleT, thinkT, aliveT, noiseT, firmT, fillT, sureT].forEach((t) => D.cancel(t)); goT = 0; closeYou(); stopSound(); closeMe(true); hold = []; held = 0; notes = []; clip = []; clipMs = 0; kept = null; muted = parked = quiet = hush = opening = moving = busy = clockOn = false; gate = 0; set('off'); emit('end', { why: why || 'stop', text: text || '' }); }

  api = {
    async start(o = {}) {
      if (state !== 'off') return { ok: true }; mode = o.mode || 'talk'; quiet = genOver = noisy = false; noises = 0; cutText = ''; heardAt = -1e9; retry = 0; you = me = null; lastMe = ''; firstAt = 0; E = ear(); if (!o.goon) { handle = ''; tape = []; if (!o.keep) thread.length = 0; } state = 'opening'; emit('state', { state }); const t0 = D.now(), r = await connect(false);
      if (!r.ok) { if (r.why === 'stopped') return r; end(r.why, r.text); return r; } set(E.on || hold.length && voiceAt > t0 ? 'hearing' : 'listening'); D.cancel(aliveT); aliveT = D.later(keep, 5000);
      const hi = (t) => { if (t && g1 === gen && state !== 'off' && voiceAt < t0 && !(you && you.at >= t0) && !me && !busy) { note(t, true); hailAt = D.now(); D.later(() => hailed(true), 3000); } }, g1 = gen; if (o.greet && o.greet.then) o.greet.then(hi, () => {}); else hi(o.greet); return { ok: true, model, ms: D.now() - t0 };          // he already talks: no greeting on top of him
    },
    /** after a closed app: what was said before, and Google's own handle to it */
    restore(x) { if (state !== 'off' || thread.length || !x) return false; arr(x.thread).slice(-24).forEach((y) => { if (y && y.text) remember(y.who === 'you' ? 'you' : 'jarvis', y.text); }); handle = typeof x.handle === 'string' ? x.handle : ''; return thread.length > 0; },
    stop: (why) => end(why || 'stop', ''), audio, frame, type, note, mute, guard, commit,
    /** another job for the same talk (translate, practice, back): a new session that knows what was said */
    /** his first word, at once: a short line that is kept on this device, while the line to Google still opens. -> was it said */
    opener(text, pcm) { if (state === 'off' || !text || !pcm || me || busy || E.on || quiet || playing()) return false; filled = text; fillAt = soundAt = D.now(); echoTill = fillAt + pcm.length / 24 + 250; D.player.play(pcm.slice()); emit('filler', { text }); return true; },
    async turn(m, greet) { if (state === 'off') return { ok: false }; mode = m; stopSound(); closeYou(); closeMe(true); you = null; const r = await connect(true); if (!r.ok) { if (r.why !== 'stopped') end(r.why, r.text); return r; } rest(); if (greet) note(greet, true); return r; },
    /** what he said last was about the voice itself: the answer to it is not "the last answer". gag = the page does it, Google's own answer to it is not played */
    aside(gag) { const y = saidOf || you; if (!y) return; if (y.addAt) for (const x of tape) if (x.you === y && x.at < y.addAt) x.you = { at: y.at };          // a question and "louder" right behind it came as one: the answer to the question stays the last answer
      y.aside = true; if (gag) { y.gag = true; if (me && me.you === y) { hush = false; me = null; } stopSound(); closeYou(); } },
    last: () => lastAnswer(), asked: () => you,
    /** the last answer once more, the very same sound: word for word, and nothing goes to Google for it. He can talk over it */
    again() { const x = lastAnswer(); if (!x) return ''; this.aside(true); closeYou(); lastMe = x.text; again_ = true; soundAt = D.now(); for (const p of x.pcm) D.player.play(p.slice()); set('speaking'); emit('words', { who: 'jarvis', text: x.text, done: true, again: true }); return x.text; },
    /** he only wants his words written down: JARVIS's sound stays off */
    settle() { if (you && you.text) { D.cancel(settleT); settled(you, true); } },
    still(on) { quiet = !!on; if (quiet) stopSound(); }, get quiet() { return quiet; },
    drained() { soundAt = -1e9; if (busy && !genOver) D.later(() => { if (busy && !playing() && !calls.size && D.now() - gotAt > 2500) { busy = false; genOver = true; closeMe(); rest(); } }, 3000); if (state === 'speaking' && (!busy || genOver) && !calls.size) rest(); if (goT && !busy && !E.on) move(); }, cut() { if (state === 'speaking' || playing()) { D.cancel(noiseT); stopSound(); E.over(); hush = busy; closeMe(true); rest(); } },
    get state() { return state; }, get resting() { return parked && !muted; }, renew, get mode() { return mode; }, get muted() { return muted; }, get model() { return model; }, get thread() { return thread.slice(); }, get asking() { return calls.size > 0; }, get busy() { return busy || playing(); }, get handle() { return handle; }, get voiceOver() { return voiceOver; }, get cutAt() { return cutAt; }, /** ms from his last word to the first sound, the last twenty */ get quick() { return quick.slice(); },
  };
  return api;
}
export const bare = (t) => String(t || '').toLowerCase().replace(/[\u2018\u2019']/g, '').replace(/[^\p{L}\p{N} ]+/gu, ' ').replace(/\s+/g, ' ').trim();
/** "yeah", "mm-hm", "right" while JARVIS talks: a nod, not a question */
export const nod = (t) => /^(?:(?:yeah|yep|yes|yup|uh ?huh|mm+(?: ?hm+)?|hm+|mhm|ok|okay|right|sure|got it|i see|cool|nice|true|exactly|go on|ah|oh) ?)+$/.test(bare(t));
