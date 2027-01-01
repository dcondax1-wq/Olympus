/* EARS, MOUTH AND EYES of the live talk in a real browser. No protocol in here (live.js) and no page (jarvis-talk.js).
 *   createSound({ onpcm(pcm, rms), onout(level), ondrained(), onlost(why) }) -> { prime(), open(), play, clear, left, gain, volume, close(), hold(on), ctx }
 *       prime() has to run inside his tap: an iPhone gives sound and microphone only then          open() -> { ok } | { ok: false, why: 'mic' | 'nomic' | 'sound' }
 *   createCamera({ onsee(on, watching), onframe(b64), onpaper() }) -> { on, video, once(stay), send(b64 -> ok), drop(), watch(), stop() } */
const nap = (ms) => new Promise((r) => setTimeout(r, ms)), quiet = (f) => { try { return f(); } catch (e) { return undefined; } };
export function createSound(H) {
  let ctx = null, out = null, mic = null, src = null, stream = null, master = null, duck = null, end = 0, kept = -1, lock = null, live = false, shut = false, dead = 0, vol = 1, opening = null;
  const session = (type) => quiet(() => { if (navigator.audioSession) navigator.audioSession.type = type; });       // iPhone 17 and later: also with the silent switch on, and not over the earpiece
  function prime() {
    const A = window.AudioContext || window.webkitAudioContext; if (!A || !window.AudioWorkletNode) return false; session('play-and-record');
    if (!ctx || ctx.state === 'closed') { ctx = new A({ latencyHint: 'interactive' }); ctx.onstatechange = () => { if (live && ctx.state !== 'running') wake(); }; ctx.ready = ctx.audioWorklet.addModule(new URL('./worklet.js', import.meta.url)).then(() => true, () => false); }
    quiet(() => { const b = ctx.createBufferSource(); b.buffer = ctx.createBuffer(1, 1, 22050); b.connect(ctx.destination); b.start(); }); ctx.resume().catch(() => {}); return true;
  }
  /** a call or the lock screen took the sound: it comes back by itself when he does */
  async function wake() { for (let i = 0; live && ctx && ctx.state !== 'running' && i < 8; i++) { if (!document.hidden) await ctx.resume().catch(() => {}); if (ctx.state === 'running') return; await nap(400); } if (live && ctx && ctx.state !== 'running' && !document.hidden) H.onlost('paused'); }
  async function ears() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return { ok: false, why: 'nomic' }; let s; try { s = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } }); } catch (e) { return { ok: false, why: /NotReadable|Abort|TrackStart/.test(e && e.name) ? 'micbusy' : /NotFound|Overconstrained|DevicesNotFound/.test(e && e.name) ? 'nomic' : 'mic' }; }
    if (stream) stream.getTracks().forEach((t) => t.stop()); stream = s; const t = s.getAudioTracks()[0]; t.onended = () => { if (live && stream === s) again(); }; return { ok: true };
  }
  let tries = 0; async function again() { if (!live) return; if (document.hidden) { setTimeout(again, 800); return; } if (++tries > 4) { H.onlost(tries === 99 ? 'mic' : 'call'); return; } const r = await ears(); if (!r.ok && r.why === 'mic') tries = 98; if (!live) { drop(); return; } if (r.ok) { plug(); setTimeout(() => { tries = 0; }, 15000); } else { await nap(700); again(); } }          // headphones out, a phone call: the microphone is asked for again
  function plug() { quiet(() => src && src.disconnect()); src = ctx.createMediaStreamSource(stream); src.connect(mic); }
  const drop = () => { if (stream) { const s = stream; stream = null; s.getTracks().forEach((t) => { t.onended = null; t.stop(); }); } };
  /** six seconds of exact zeros is no quiet room: another app has the microphone (dead) */
  async function open() {
    if (!ctx && !prime()) return { ok: false, why: 'sound' }; const [e, w] = await Promise.all([ears(), ctx.ready]); if (!e.ok) { close(); return e; } if (!w) { close(); return { ok: false, why: 'sound' }; } live = true; tries = 0; await Promise.race([ctx.resume().catch(() => {}), nap(1200)]);
    mic = new AudioWorkletNode(ctx, 'jarvis-mic', { numberOfOutputs: 0 }); mic.port.onmessage = (m) => { if (!live) return; if (m.data.rms > 0 || shut) dead = 0; else if (++dead === 150) H.onlost('still'); H.onpcm(m.data.pcm, m.data.rms); }; out = new AudioWorkletNode(ctx, 'jarvis-out', { numberOfInputs: 0, outputChannelCount: [1] }); duck = ctx.createGain(); master = ctx.createGain(); master.gain.value = vol; const top = ctx.createDynamicsCompressor(); top.threshold.value = -6; top.ratio.value = 12; out.connect(duck).connect(master).connect(top).connect(ctx.destination);
    out.port.onmessage = (m) => { const d = m.data; if (d.left != null) { if (kept < 0) end = performance.now() + d.left; H.onout(d.level); } if (d.drained) { end = 0; H.onout(0); H.ondrained(); } }; plug(); awake(); if (ctx.state !== 'running') wake(); document.addEventListener('visibilitychange', seen); return { ok: true };
  }
  const awake = () => { if (navigator.wakeLock && !document.hidden && live) navigator.wakeLock.request('screen').then((l) => { if (!live) l.release(); else lock = l; }, () => {}); };
  const seen = () => { if (document.hidden || !live) return; awake(); if (ctx.state !== 'running') wake(); };
  function close() { live = shut = false; dead = 0; document.removeEventListener('visibilitychange', seen); drop(); [mic, out].forEach((n) => quiet(() => { n.port.postMessage({ stop: 1 }); n.port.onmessage = null; n.disconnect(); })); quiet(() => src.disconnect()); mic = out = src = null; end = 0; if (lock) { lock.release().catch(() => {}); lock = null; } const c = ctx; ctx = null; if (c) c.close().catch(() => {}); session('auto'); }
  return {
    prime, open: () => (opening = opening || open().finally(() => { opening = null; })), close, get ctx() { return ctx; }, get live() { return live; },
    play(pcm) { if (!out) return; if (kept >= 0) kept += pcm.length / 24; end = Math.max(performance.now() + 80, end) + pcm.length / 24; out.port.postMessage({ pcm }, [pcm.buffer]); }, clear() { end = 0; kept = -1; if (out) out.port.postMessage({ clear: 1 }); }, left: () => (kept >= 0 ? kept : Math.max(0, end - performance.now())),
    /** he talks over JARVIS: silence at once, nothing is lost; still(false) = on from the same place */
    still(on) { if (!out || on === (kept >= 0)) return; if (on) kept = Math.max(0, end - performance.now()); else { end = performance.now() + kept; kept = -1; } out.port.postMessage({ hold: !!on }); },
    /** a short sound of its own, beside everything else: "mm-hm" while he talks */
    hum(pcm, v = 0.5) { if (!ctx || !master || ctx.state !== 'running') return false; const b = ctx.createBuffer(1, pcm.length, 24000), f = b.getChannelData(0), s = ctx.createBufferSource(), g = ctx.createGain(); for (let i = 0; i < pcm.length; i++) f[i] = pcm[i] / 32768; g.gain.value = v; s.buffer = b; s.connect(g).connect(master); s.onended = () => quiet(() => { s.disconnect(); g.disconnect(); }); s.start(); return true; },
    gain(v) { if (duck) duck.gain.setTargetAtTime(v, ctx.currentTime, 0.02); }, volume(v) { vol = v; if (master) master.gain.setTargetAtTime(v, ctx.currentTime, 0.05); },
    hold(on) { shut = !!on; if (stream) stream.getAudioTracks().forEach((t) => { t.enabled = !on; }); },          // muted = the microphone itself is silent, not only the line
  };
}

/** does this small picture look like a printed page: bright, grey, with many hard thin edges? Only used to ask first; a mistake costs him one tap */
export function looksLikePaper(d, w, h) {
  let bright = 0, edge = 0, n = 0; for (let y = 0; y < h; y++) for (let x = 1; x < w; x++) { const i = (y * w + x) * 4, a = Math.max(d[i], d[i + 1], d[i + 2]), b = Math.min(d[i], d[i + 1], d[i + 2]), l = (d[i] * 3 + d[i + 1] * 6 + d[i + 2]) / 10, j = i - 4, m = (d[j] * 3 + d[j + 1] * 6 + d[j + 2]) / 10; n++; if (l > 150 && a - b < 46) bright++; if (Math.abs(l - m) > 40) edge++; }
  return bright / n > 0.3 && edge / n > 0.05;
}
export function createCamera(H) {
  const video = document.createElement('video'); video.playsInline = true; video.muted = true; video.setAttribute('playsinline', ''); video.setAttribute('aria-label', 'What the camera sees'); const cv = document.createElement('canvas'), small = document.createElement('canvas'); small.width = 160; small.height = 120;
  let s = null, held = null, watching = false, t = 0, face = 'environment', gen = 0; const say = () => H.onsee(!!s, watching);
  async function open() { if (s) return { ok: true }; const g = ++gen; let x; try { x = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: face }, width: { ideal: 1280 }, height: { ideal: 960 } } }); } catch (e) { return { ok: false, why: /NotFound|Overconstrained/.test(e && e.name) ? 'I do not find a camera here.' : 'The camera is blocked for this site. He can allow it in the settings.' }; } if (g !== gen) { x.getTracks().forEach((k) => k.stop()); return { ok: false, why: 'He closed the camera.' }; } s = x; s.getVideoTracks()[0].onended = stop; video.srcObject = s; say(); await video.play().catch(() => {}); for (let i = 0; i < 30 && !video.videoWidth; i++) await nap(50); await nap(350); return video.videoWidth ? { ok: true } : (stop(), { ok: false, why: 'The camera shows nothing.' }); }
  function shot() { const W = video.videoWidth, h = video.videoHeight, k = Math.min(1, 1024 / Math.max(W, h)); if (!W) return null; cv.width = Math.round(W * k); cv.height = Math.round(h * k); cv.getContext('2d').drawImage(video, 0, 0, cv.width, cv.height); const c = small.getContext('2d', { willReadFrequently: true }); c.drawImage(video, 0, 0, 160, 120); return { b64: cv.toDataURL('image/jpeg', 0.72).split(',')[1], paper: looksLikePaper(c.getImageData(0, 0, 160, 120).data, 160, 120) }; }          // drawn anew on a canvas: no place, no camera details inside
  function stop() { gen++; clearInterval(t); t = 0; watching = false; held = null; if (s) { s.getTracks().forEach((k) => { k.onended = null; k.stop(); }); s = null; video.srcObject = null; } say(); }
  const beat = () => { if (document.hidden) { stop(); return; } const f = shot(); if (!f) return; if (f.paper) { H.onpaper(true); return; } H.onpaper(false); H.onframe(f.b64); };
  return {
    video, get on() { return !!s; }, get watching() { return watching; }, stop,
    async once(stay) { const r = await open(); if (!r.ok) return r; const f = shot(); if (!f) { stop(); return { ok: false, why: 'The camera shows nothing.' }; } held = f.b64; if (!stay && !watching) setTimeout(() => { if (!watching && !held) stop(); }, 1500); return { ok: true, paper: f.paper }; },
    send() { const f = held; held = null; if (!watching) setTimeout(() => { if (!watching && !held) stop(); }, 1500); return f ? H.onframe(f) : false; }, drop() { held = null; if (!watching) stop(); },
    async watch() { const r = await open(); if (!r.ok) return r; if (!watching) { watching = true; say(); beat(); t = setInterval(beat, 1100); } return { ok: true }; },
    async turn() { face = face === 'environment' ? 'user' : 'environment'; const w = watching; if (!s) return; stop(); if (w) await this.watch(); else await open(); },
  };
}
