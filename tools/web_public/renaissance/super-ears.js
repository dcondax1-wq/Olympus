/* ASK ACROSS THE ROOM (wave 12-26): "JARVIS, how are my accounts?" without touching anything. OFF until he switches it on.
 *   createEars({ onask(text), onstate({ on, phase, line, local }), busy() -> is JARVIS talking, SR }) -> { start(), stop(), on(), can }
 * What it does with sound: the browser's own speech service turns it into words. When the browser can do that on the computer itself it is told to; when
 * it cannot, the browser sends the sound to its maker's service while this is on, and the page says so before and during. Words without his name are thrown
 * away at once: never shown, kept, or asked. Nothing is stored. Pure enough for node: SR (the recognizer), timers and clock can be handed in. */
import { wakeOf } from './super-data.js?v=1';
const QUIET = /^(stop|quiet|be quiet|enough|thanks?|thank you|thats all|shut up|never ?mind|hush)\b/i;
export const LINES = {
  off: 'Listening is off.', none: 'This browser cannot listen by itself. Use Chrome or Edge, or press Talk.', local: 'Say "JARVIS" and ask. The sound stays on this computer.',
  cloud: 'Say "JARVIS" and ask. While this is on, the browser\'s own online service turns the sound into words.', yes: 'Yes? I am listening.', no: 'The microphone is blocked for this page. Allow it in the address bar, then switch this on again.', wait: 'No connection to the browser\'s speech service. I keep trying.' };
export function createEars(o0) {
  const o = o0 || {}, w = typeof window !== 'undefined' ? window : {}, SR = o.SR || w.SpeechRecognition || w.webkitSpeechRecognition || null, T = o.setTimeout || ((f, ms) => setTimeout(f, ms)), C = o.clearTimeout || ((x) => clearTimeout(x)), now = o.now || (() => Date.now());
  let on = false, rec = null, local = false, armed = 0, again = 0, fails = 0, phase = 'off', timer = 0;
  const tell = (p, line) => { phase = p; if (o.onstate) o.onstate({ on, phase: p, local, line: line || (p === 'off' ? LINES.off : local ? LINES.local : LINES.cloud) }); };
  const busy = () => !!(o.busy && o.busy());
  function hear(text, final) {
    const t = String(text || '').trim(); if (!t) return; const k = wakeOf(t);
    if (busy()) { if (final && k.hit && QUIET.test(k.ask) && o.onstop) o.onstop(); return; }                          // he is talking: his own voice must not wake him
    if (armed && now() > armed) armed = 0;
    if (k.hit && !final) { if (phase !== 'heard') tell('heard', LINES.yes); return; }
    if (!final) return;
    if (k.hit && QUIET.test(k.ask)) { armed = 0; if (o.onstop) o.onstop(); tell('waiting'); return; }
    if (k.hit && k.ask.replace(/[^a-z0-9]/gi, '').length >= 3) { armed = 0; tell('waiting'); o.onask(k.ask); return; }
    if (k.hit) { armed = now() + 8000; tell('heard', LINES.yes); C(timer); timer = T(() => { if (on && armed && now() >= armed) { armed = 0; tell('waiting'); } }, 8100); return; }
    if (armed) { armed = 0; tell('waiting'); o.onask(t); return; }
    if (phase === 'heard') tell('waiting');
  }
  function open() {
    if (!on) return; C(again); let r; try { r = new SR(); } catch (_) { on = false; tell('off', LINES.none); return; }
    rec = r; r.lang = 'en-US'; r.continuous = true; r.interimResults = true; r.maxAlternatives = 1; if (local) { try { r.processLocally = true; } catch (_) { local = false; } }
    r.onresult = (e) => { if (rec !== r) return; fails = 0; for (let i = e.resultIndex || 0; i < e.results.length; i++) { const x = e.results[i]; hear(x[0] && x[0].transcript, !!x.isFinal); } };
    r.onerror = (e) => { if (rec !== r) return; const c = e && e.error; if (c === 'not-allowed' || c === 'service-not-allowed') { on = false; tell('off', LINES.no); } else if (c === 'language-not-supported' && local) { local = false; } else if (c === 'network' || c === 'audio-capture') { fails++; tell('waiting', c === 'network' ? LINES.wait : 'No microphone found.'); } };
    r.onend = () => { if (rec !== r) return; rec = null; if (on) again = T(open, Math.min(60000, 250 * Math.pow(2, fails))); };
    try { r.start(); } catch (_) { rec = null; fails++; again = T(open, Math.min(60000, 1000 * fails)); }
  }
  return {
    can: !!SR, on: () => on, local: () => local,
    async start() {
      if (on) return true; if (!SR) { tell('off', LINES.none); return false; } on = true; fails = 0; armed = 0;
      try { if (typeof SR.available === 'function') { const q = { langs: ['en-US'], processLocally: true }, a = await SR.available(q); if (a === 'available') local = true; else if (/^download/.test(a) && typeof SR.install === 'function') SR.install(q).then((ok) => { if (ok && on) { local = true; if (rec) { try { rec.stop(); } catch (_) { /* restarts by itself */ } } tell('waiting'); } }).catch(() => {}); } } catch (_) { local = false; }
      if (!on) return false; tell('waiting'); open(); return true;
    },
    stop(line) { const was = on; on = false; armed = 0; C(again); C(timer); const r = rec; rec = null; if (r) { try { r.abort(); } catch (_) { /* gone */ } } if (was || line) tell('off', line); },
    hear,
  };
}
