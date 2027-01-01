// "HEY JARVIS" AND TWO CLAPS while an Olympus page is open. Off until he turns it on; one switch ('jarvis.wake' = word | claps); a sign stands on the page while it listens.
// Word: the browser's own recognition, on the device where the browser has that (Chrome: processLocally). Where it has not, the sound goes to the browser's maker while it
//   listens: he is told that sentence first and has to say yes to it ('jarvis.wake.net'). No recognition at all: he is told so. Claps are measured here in the page, always.
// It stops at once when the page is hidden or left, while the sheet is open and while anything else uses the microphone; and it gives up honestly when the browser refuses.
//   means(text) -> null | { rest }     "hey jarvis, how is ATLAS" -> { rest: "how is ATLAS" }       pure, tested in node
//   createWake({ win, onWake(rest), onState({ on, line, how }), claps }) -> { support(), turn(how, yes), off(), pause(), resume(), on }
export const KEY = 'jarvis.wake', NET = 'jarvis.wake.net';
export function means(text) { const m = /(?:^|[\s,.!?])(?:hey|hay|hi|ok|okay|a)[ ,]+(?:jarvis|jervis|travis|charvis|javis|jarvi|jar vis|jarvus)\b[ ,.!?]*(.*)$/i.exec(' ' + String(text || '')) || /^\s*(?:jarvis)\b[ ,.!?]*(.*)$/i.exec(String(text || '')); return m ? { rest: m[1].trim() } : null; }
const WHO = (ua) => (/\bEdg\//.test(ua) ? 'Microsoft' : /Chrome|CriOS/.test(ua) ? 'Google' : /Safari/.test(ua) ? 'Apple' : 'the maker of this browser');
export function createWake(o) {
  const W = o.win || window, D = W.document, nav = W.navigator || {}, box = W.localStorage, get = (k) => { try { return box.getItem(k); } catch (_) { return null; } }, put = (k, v) => { try { if (v) box.setItem(k, v); else box.removeItem(k); } catch (_) { /* this page only */ } };
  const SR = W.SpeechRecognition || W.webkitSpeechRecognition; let how = '', rec = null, held = false, local = false, bad = 0, born = 0, timer = 0, stopClaps = null, seq = 0;
  const tell = (on, line) => o.onState({ on, line: line || '', how });
  /** -> { word: 'local' | 'net' | 'load' | '', claps: bool, line } : asked of the browser, never guessed from its name */
  async function support() {
    const claps = !!(nav.mediaDevices && nav.mediaDevices.getUserMedia && (W.AudioContext || W.webkitAudioContext)); if (!SR) return { word: '', claps, line: 'This browser gives web pages no speech recognition, so "Hey JARVIS" cannot work here. Two claps can, and "Hey Siri" with the JARVIS shortcut.' };
    let s = ''; try { if (SR.available) s = await SR.available({ langs: ['en-US'], processLocally: true }); } catch (_) { s = ''; }
    if (s === 'available') return { word: 'local', claps, line: 'The words are worked out on this device.' }; if (s === 'downloadable' || s === 'downloading') return { word: 'load', claps, line: 'This browser can work the words out on this device, after one download.' };
    return { word: 'net', claps, line: `This browser does not promise to work the words out on this device: while I listen, the sound may go to ${WHO(nav.userAgent || '')}.` };
  }
  function drop() { clearTimeout(timer); const r = rec; rec = null; if (r) { r.onend = r.onresult = r.onerror = null; try { r.abort(); } catch (_) { /* ended */ } } if (stopClaps) { stopClaps(); stopClaps = null; } ++seq; }
  function fail(line) { drop(); how = ''; put(KEY, ''); tell(false, line); }
  function word() {
    if (rec || held || D.hidden || how !== 'word') return; let r; try { r = new SR(); } catch (_) { return fail('This browser refused speech recognition.'); }
    r.lang = 'en-US'; r.continuous = true; r.interimResults = true; if (local) r.processLocally = true; rec = r; born = Date.now(); let done = false;
    r.onresult = (e) => { if (rec !== r || done) return; bad = 0; const x = e.results[e.results.length - 1], hit = means(x[0].transcript); if (!hit) return; clearTimeout(timer); if (x.isFinal && hit.rest) { fire(hit.rest); return; } timer = setTimeout(() => fire(hit.rest), hit.rest ? 1300 : 900); };
    const fire = (rest) => { if (done || rec !== r) return; done = true; hold(); o.onWake(rest); };
    r.onerror = (e) => { const k = e && e.error; if (rec !== r) return; if (k === 'not-allowed' || k === 'service-not-allowed') { rec = null; if (bad > 0 || k === 'service-not-allowed') fail(k === 'service-not-allowed' ? 'This browser does not allow speech recognition in this window. On an iPhone, open Olympus in Safari, or use two claps or "Hey Siri".' : 'The microphone is blocked for this page.'); else { bad = 1; tell(false, 'Tap the sign once and I listen again.'); } } else if (k === 'language-not-supported' && local) { local = false; fail('The words for this language are not on this device yet.'); } };
    r.onend = () => { if (rec !== r) return; rec = null; if (done) return; if (Date.now() - born < 900 && ++bad > 4) return fail('This browser keeps closing the microphone, so I stopped. Two claps or "Hey Siri" work instead.'); timer = setTimeout(word, bad ? 900 : 150); };
    try { r.start(); tell(true, 'Listening for "Hey JARVIS"'); } catch (_) { rec = null; fail('Voice could not start here.'); }
  }
  async function clap() {
    if (stopClaps || held || D.hidden || how !== 'claps') return; const my = ++seq; let s = null, A = null, t = 0;
    const end = () => { clearInterval(t); if (s) s.getTracks().forEach((x) => x.stop()); if (A) A.close().catch(() => {}); }; stopClaps = end;
    try {
      s = await nav.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } }); if (my !== seq) return end(); A = new (W.AudioContext || W.webkitAudioContext)(); if (A.state === 'suspended') await Promise.race([A.resume(), new Promise((ok) => setTimeout(ok, 400))]); if (my !== seq) return end();
      if (A.state !== 'running') { drop(); return tell(false, 'Tap the sign once and I listen for claps.'); }
      const n = A.createAnalyser(); n.fftSize = 2 ** Math.round(Math.log2(A.sampleRate * .02)); const x = new Float32Array(n.fftSize), feed = (await o.claps())(); if (my !== seq) return end(); A.createMediaStreamSource(s).connect(n); let was = A.currentTime;
      t = setInterval(() => { const now = A.currentTime; if (now === was) return; n.getFloatTimeDomainData(x); const hit = feed(x, now); was = now; if (hit) { hold(); o.onWake(''); } }, 20); s.getTracks()[0].onended = () => { if (my === seq) fail('The microphone was taken away.'); }; tell(true, 'Listening for two claps');
    } catch (_) { end(); if (my === seq) { stopClaps = null; fail('The microphone is blocked for this page, so I cannot hear claps.'); } }
  }
  const go = () => { if (how === 'claps') clap(); else word(); }, hold = () => { held = true; drop(); tell(false, ''); };
  D.addEventListener('visibilitychange', () => { if (D.hidden) { drop(); tell(false, ''); } else if (how && !held) go(); }); W.addEventListener('pagehide', () => { drop(); tell(false, ''); });
  return {
    support, get on() { return !!how; }, get how() { return how; }, get open() { return !!rec || !!stopClaps; },
    /** inside a tap or his words. yes = he agreed that the sound may leave the device. -> { on, line, ask? } */
    async turn(want, yes) {
      const S = await support(); drop(); how = ''; bad = 0;
      if (want === 'claps') { if (!S.claps) return { on: false, line: 'This browser gives web pages no microphone.' }; how = 'claps'; put(KEY, 'claps'); if (!held) go(); return { on: true, line: 'Clap twice while an Olympus page is open. The sound stays on this device. When you leave the page I hear nothing.' }; }
      if (!S.word) return { on: false, line: S.line }; if (S.word === 'load' && SR.install) { let ok = false; try { ok = await SR.install({ langs: ['en-US'], processLocally: true }); } catch (_) { ok = false; } if (ok) S.word = 'local'; }
      local = S.word === 'local'; if (!local && !yes && get(NET) !== '1') return { on: false, ask: true, line: (S.word === 'net' ? S.line : (await support()).line) + ' Listen anyway?' }; if (!local) put(NET, '1');
      how = 'word'; put(KEY, 'word'); if (!held) go(); return { on: true, line: `Say "Hey JARVIS" while an Olympus page is open. ${local ? S.line : 'When you leave the page I hear nothing.'}` };
    },
    async back() { const k = get(KEY); if (k !== 'word' && k !== 'claps') return; const S = await support(); if (k === 'word' && (!S.word || (S.word !== 'local' && get(NET) !== '1'))) return put(KEY, ''); local = S.word === 'local'; how = k; go(); },
    off() { drop(); how = ''; put(KEY, ''); tell(false, ''); }, pause: hold, resume() { held = false; if (how) go(); }, again() { bad = 0; held = false; drop(); go(); },
  };
}
