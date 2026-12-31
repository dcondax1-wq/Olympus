/* A pretend Google Live server that speaks the protocol of Google's own pages (read 2026-12-30, field by field again 12-31: api-reference/live) and is STRICT: an unknown field, a wrong rate, a second picture inside a second or an answer to a
 * call nobody made closes the line the way the real one does. Used in node (tests/test_live_core.mjs, socket()) and in the browser (tests/test_live_page.cjs, playwright routeWebSocket).
 *   const G = new Google({ reject, onhello, onaudio, ... })      G.open(url, { send, close }) -> S      S.take(text)      S.say('words', ms)  S.hears('words')  S.call(name, args)  S.interrupt()  S.goAway('10s')  S.drop(code, reason) */
const TOP = { setup: 1, clientContent: 1, realtimeInput: 1, toolResponse: 1 };
const SETUP = { model: 1, generationConfig: 1, systemInstruction: 1, tools: 1, realtimeInputConfig: 1, sessionResumption: 1, contextWindowCompression: 1, inputAudioTranscription: 1, outputAudioTranscription: 1, proactivity: 1, historyConfig: 1, labels: 1 };
const GEN = { responseModalities: 1, speechConfig: 1, temperature: 1, thinkingConfig: 1, mediaResolution: 1 };
const HEAR = { languageCodes: 1, customVocabulary: 1, wordTimestamp: 1, diarization: 1, mode: 1 }, VAD = { disabled: 1, startOfSpeechSensitivity: 1, endOfSpeechSensitivity: 1, prefixPaddingMs: 1, silenceDurationMs: 1 }, TURN = { automaticActivityDetection: 1, activityHandling: 1, turnCoverage: 1 }, SPEECH = { voiceConfig: 1, languageCode: 1 }, FN = { name: 1, description: 1, parameters: 1, behavior: 1, response: 1 };
const VOICES30 = 'Zephyr Puck Charon Kore Fenrir Leda Orus Aoede Callirrhoe Autonoe Enceladus Iapetus Umbriel Algieba Despina Erinome Algenib Rasalgethi Laomedeia Achernar Alnilam Schedar Gacrux Pulcherrima Achird Zubenelgenubi Vindemiatrix Sadachbia Sadaltager Sulafat'.split(' ');
const tone = (ms, hz = 180) => { const n = Math.round(24 * ms), b = Buffer.alloc(n * 2); for (let i = 0; i < n; i++) b.writeInt16LE(Math.round(9000 * Math.sin(2 * Math.PI * hz * i / 24000)), i * 2); return b.toString('base64'); };

class Session {
  constructor(G, url, wire) { this.G = G; this.wire = wire; this.url = String(url); this.key = decodeURIComponent((/[?&]key=([^&]*)/.exec(this.url) || [])[1] || ''); this.up = false; this.over = false; this.setup = null; this.got = []; this.audio = 0; this.loud = 0; this.frames = 0; this.frameAt = -1e9; this.calls = new Map(); this.talkingTill = 0; this.n = 0; this.wrong = ''; }
  tell(m) { if (!this.over) this.wire.send(JSON.stringify(m)); }
  drop(code, reason) { if (this.over) return; this.over = true; if (code === 1007 || code === 1008) this.wrong = reason; this.wire.close(code, reason); }
  gone() { this.over = true; }
  bad(name, at) { this.G.wrongs.push(`${name} at ${at}`); this.drop(1007, `Invalid JSON payload received. Unknown name "${name}" at '${at}': Cannot find field.`); return false; }
  only(o, ok, at) { for (const k of Object.keys(o || {})) if (!ok[k]) return this.bad(k, at); return true; }
  take(text) {
    if (this.over) return; let m; try { m = JSON.parse(text); } catch (e) { this.drop(1007, 'Invalid JSON payload received.'); return; } this.got.push(m); if (!this.only(m, TOP, 'message')) return;
    if (!this.up) { if (!m.setup) { this.drop(1007, 'setup must be the first message'); return; } this.hello(m.setup); return; }
    if (m.setup) { this.drop(1007, 'setup can be sent only once'); return; }
    if (m.realtimeInput) this.live(m.realtimeInput); if (m.clientContent) this.content(m.clientContent); if (m.toolResponse) this.answer(m.toolResponse);
  }
  hello(s) {
    this.setup = s; const G = this.G; if (!this.only(s, SETUP, 'setup') || !this.only(s.generationConfig, GEN, 'setup.generation_config')) return; const model = String(s.model).replace('models/', '');
    const arg = (why) => { this.G.wrongs.push(why); this.drop(1007, 'Request contains an invalid argument: ' + why); return true; };
    if (!/^models\/[a-z0-9.-]+$/.test(s.model || '')) return void arg('model'); if (String((s.generationConfig || {}).responseModalities) !== 'AUDIO') return void arg('responseModalities'); if (!s.systemInstruction || !s.systemInstruction.parts.every((p) => typeof p.text === 'string' && p.text)) return void arg('systemInstruction');
    const sp = (s.generationConfig || {}).speechConfig; if (sp) { if (!this.only(sp, SPEECH, 'speech_config')) return; if (sp.languageCode && !/^[a-z]{2,3}(-[A-Z][A-Za-z]+)?$/.test(sp.languageCode)) return void arg('languageCode'); const v = sp.voiceConfig && sp.voiceConfig.prebuiltVoiceConfig; if (sp.voiceConfig && !(v && VOICES30.includes(v.voiceName))) return void arg('voice'); }
    for (const k of ['inputAudioTranscription', 'outputAudioTranscription']) if (s[k]) { if (!this.only(s[k], HEAR, k)) return; if (s[k].customVocabulary && (!Array.isArray(s[k].customVocabulary) || s[k].customVocabulary.length > 1000)) return void arg('customVocabulary'); }
    const ri = s.realtimeInputConfig; if (ri) { const a = ri.automaticActivityDetection || {}; if (!this.only(ri, TURN, 'realtime_input_config') || !this.only(a, VAD, 'automatic_activity_detection')) return; if (a.startOfSpeechSensitivity && !/^START_SENSITIVITY_(HIGH|LOW)$/.test(a.startOfSpeechSensitivity) || a.endOfSpeechSensitivity && !/^END_SENSITIVITY_(HIGH|LOW)$/.test(a.endOfSpeechSensitivity) || [a.prefixPaddingMs, a.silenceDurationMs].some((x) => x != null && !Number.isInteger(x))) return void arg('activity detection'); }
    if (s.sessionResumption && !this.only(s.sessionResumption, { handle: 1 }, 'session_resumption') || s.contextWindowCompression && !this.only(s.contextWindowCompression, { slidingWindow: 1, triggerTokens: 1 }, 'context_window_compression')) return; if (model === 'gemini-live-1' && s.historyConfig) return void arg('historyConfig');
    const T = (p) => { if (!p || !/^(OBJECT|STRING|ARRAY|BOOLEAN|INTEGER|NUMBER)$/.test(p.type)) return false; if (p.type === 'ARRAY') return T(p.items); if (p.type === 'OBJECT') return Object.keys(p.properties || {}).length > 0 && Object.values(p.properties).every(T) && (p.required || []).every((k) => p.properties[k]); return !p.enum || p.type === 'STRING'; };
    for (const t of s.tools || []) { if (!this.only(t, { functionDeclarations: 1, googleSearch: 1 }, 'tools')) return; for (const f of t.functionDeclarations || []) { if (!this.only(f, FN, 'function_declarations')) return; if (!/^[a-zA-Z_][\w.:-]{0,63}$/.test(f.name) || f.parameters && !T(f.parameters) || f.behavior && !/^(BLOCKING|NON_BLOCKING)$/.test(f.behavior)) return void arg('function ' + f.name); } }
    if (/^bad/.test(this.key)) { this.drop(1007, 'API key not valid. Please pass a valid API key.'); return; }
    const no = G.o.reject && G.o.reject(model, s, G.all.length); if (no) { this.drop(no[0], no[1]); return; } if (G.o.silent) return;
    if (s.sessionResumption && s.sessionResumption.handle && !G.handles.has(s.sessionResumption.handle)) { this.drop(1008, 'Session resumption handle not found or expired'); return; }
    this.model = model; this.resumed = !!(s.sessionResumption && s.sessionResumption.handle); setTimeout(() => { if (this.over) return; this.up = true; this.tell({ setupComplete: {} }); if (s.sessionResumption) this.handle(); if (G.o.onhello) G.o.onhello(this); }, G.o.lag || 5);
  }
  handle() { const h = 'h' + (this.G.handles.size + 1); this.G.handles.add(h); this.tell({ sessionResumptionUpdate: { newHandle: h, resumable: true } }); return h; }
  live(r) {
    if (!this.only(r, { audio: 1, video: 1, text: 1, audioStreamEnd: 1, activityStart: 1, activityEnd: 1 }, 'realtime_input')) return;
    if (r.audio) { if (r.audio.mimeType !== 'audio/pcm;rate=16000') { this.drop(1007, 'Request contains an invalid argument.'); return; } const b = Buffer.from(r.audio.data, 'base64'); this.audio += b.length / 2; let top = 0; for (let i = 0; i + 1 < b.length; i += 2) top = Math.max(top, Math.abs(b.readInt16LE(i))); if (top > 500) this.loud += b.length / 2; if (this.G.o.onaudio) this.G.o.onaudio(this, b, top); }
    if (r.audioStreamEnd) this.ended = (this.ended || 0) + 1;
    if (r.video) { const now = Date.now(); if (r.video.mimeType !== 'image/jpeg' || now - this.frameAt < 900) { this.G.wrongs.push('picture too soon or no jpeg'); this.drop(1007, 'Request contains an invalid argument.'); return; } this.frameAt = now; this.frames++; this.frame = r.video.data; if (this.G.o.onframe) this.G.o.onframe(this); }
  }
  content(c) { if (!this.only(c, { turns: 1, turnComplete: 1 }, 'client_content')) return; if ((c.turns || []).some((t) => t.role !== 'user')) { this.G.wrongs.push('role model'); this.drop(1007, 'Request contains an invalid argument.'); return; } const text = (c.turns || []).map((t) => t.parts.map((p) => p.text).join(' ')).join('\n'); (this.texts = this.texts || []).push(text); if (this.G.o.ontext) this.G.o.ontext(this, text, !!c.turnComplete); }
  answer(t) { for (const f of t.functionResponses || []) { if (!this.calls.has(f.id)) { this.G.wrongs.push('answer to no call ' + f.id); this.drop(1007, 'Request contains an invalid argument.'); return; } const ok = this.calls.get(f.id); if (!(f.response && f.response.still_working)) this.calls.delete(f.id); ok(f.response); } }
  /* ---- what the pretend JARVIS does */
  say(words, ms = 600, { end = true, step = 200, hz } = {}) { const parts = Math.max(1, Math.round(ms / step)), w = String(words).split(' '); for (let i = 0; i < parts; i++) { const t = w.slice(Math.floor(i * w.length / parts), Math.floor((i + 1) * w.length / parts)).join(' '); this.tell({ serverContent: { modelTurn: { parts: [{ inlineData: { mimeType: 'audio/pcm;rate=24000', data: tone(step, hz) } }] } } }); if (t) this.tell({ serverContent: { outputTranscription: { text: (i ? ' ' : '') + t } } }); } if (end) this.finish(); }
  finish() { this.tell({ serverContent: { generationComplete: true } }); this.tell({ serverContent: { turnComplete: true } }); if (this.setup.sessionResumption) this.handle(); }
  hears(words) { this.tell({ serverContent: { inputTranscription: { text: words } } }); }
  interrupt() { this.tell({ serverContent: { interrupted: true } }); this.tell({ serverContent: { turnComplete: true } }); }
  call(name, args = {}, id = 'f' + (++this.n)) { return new Promise((ok) => { this.calls.set(id, ok); this.tell({ toolCall: { functionCalls: [{ id, name, args }] } }); }); }
  cancel(id) { this.calls.delete(id); this.tell({ toolCallCancellation: { ids: [id] } }); }
  goAway(left = '10s') { this.tell({ goAway: { timeLeft: left } }); }
}
class Google {
  constructor(o = {}) { this.o = o; this.all = []; this.handles = new Set(); this.wrongs = []; }
  open(url, wire) { const s = new Session(this, url, wire); this.all.push(s); return s; }
  get last() { return this.all[this.all.length - 1]; }
  /** a WebSocket for node: same shape, binary frames like the real one (Google sends its JSON as binary) */
  socket(url) { const G = this; const ws = { readyState: 0, binaryType: '', send(t) { s.take(t); }, close(code) { if (ws.readyState > 1) return; ws.readyState = 3; s.gone(); } };
    const s = G.open(url, { send: (t) => setImmediate(() => { if (ws.readyState === 1 && ws.onmessage) ws.onmessage({ data: new TextEncoder().encode(t).buffer }); }), close: (code, reason) => setImmediate(() => { if (ws.readyState > 1) return; ws.readyState = 3; if (ws.onclose) ws.onclose({ code, reason }); }) });
    setTimeout(() => { if (ws.readyState) return; ws.readyState = 1; if (ws.onopen) ws.onopen(); }, 1); return ws; }
}
module.exports = { Google, tone };
