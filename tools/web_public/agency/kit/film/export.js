/* Turns a cut into a file on this phone: an exact-loop mp4 (the phone's own encoder), or a still picture. Nothing is uploaded. */
import { createPainter, loadScene } from './film.js?v=1';
import { writeMp4 } from './mp4.js?v=1';

export const SHAPES = { reel: { name: 'Reel or story', w: 1080, h: 1920 }, post: { name: 'Post', w: 1080, h: 1350 }, square: { name: 'Square', w: 1080, h: 1080 }, wide: { name: 'Website or YouTube', w: 1920, h: 1080 } };
const FPS = 30, FONT = '-apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, Helvetica, Arial, sans-serif';

export function lines(cx, text, max) { const out = []; let l = ''; for (const w of text.split(/\s+/).filter(Boolean)) { const t = l ? l + ' ' + w : w; if (l && cx.measureText(t).width > max) { out.push(l); l = w; } else l = t; } if (l) out.push(l); return out; }
/* the words, drawn like the site draws them: business name, headline, one line, inside the safe area of a reel */
export function drawWords(cx, w, h, words) {
  if (!words || !(words.head || words.name)) return; const wide = w > h * 1.15, tall = h > w * 1.6, u = Math.min(w, h), x = wide ? w * .06 : u * .075, max = wide ? w * .40 : w - x * 2; cx.save(); cx.fillStyle = '#fff'; cx.textBaseline = 'alphabetic';
  let fs = Math.round(u * (wide ? .092 : .104)), ls; do { cx.font = `700 ${fs}px ${FONT}`; try { cx.letterSpacing = `${-fs * .022}px`; } catch (e) { /* older phones */ } ls = lines(cx, words.head || '', max); fs -= 4; } while (fs > u * .05 && (ls.length > (wide ? 4 : 3) || ls.some(l => cx.measureText(l).width > max))); fs += 4;
  let y = wide ? h / 2 - (ls.length * fs * 1.06) / 2 : tall ? h * .135 : h * .085; const nm = Math.round(u * .034);
  if (words.name) { cx.font = `600 ${nm}px ${FONT}`; try { cx.letterSpacing = '0px'; } catch (e) { /* */ } cx.globalAlpha = .86; cx.fillText(words.name, x, y, max); cx.globalAlpha = 1; } y += fs * 1.28;
  cx.font = `700 ${fs}px ${FONT}`; try { cx.letterSpacing = `${-fs * .022}px`; } catch (e) { /* */ } for (const l of ls) { cx.fillText(l, x, y); y += fs * 1.06; }
  if (words.line) { cx.font = `400 ${Math.round(u * .037)}px ${FONT}`; try { cx.letterSpacing = '0px'; } catch (e) { /* */ } cx.globalAlpha = .86; y += u * .012; for (const l of lines(cx, words.line, max * .96).slice(0, 3)) { cx.fillText(l, x, y); y += u * .053; } } cx.restore();
}
function stage(cut, scene, shape, words) {
  const { w, h } = shape, gl = document.createElement('canvas'); gl.width = w; gl.height = h; const P = createPainter(gl); if (!P) throw new Error('This browser cannot draw films.');
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const cx = cv.getContext('2d', { alpha: false }); const calm = !!(words && (words.head || words.name));
  return { cv, frame(p) { if (!P.draw(scene, scene.looks[cut.look], p, { calm, zoom: cut.zoom, x: cut.x, y: cut.y })) throw new Error('The graphics chip was busy. Try again.'); cx.drawImage(gl, 0, 0); drawWords(cx, w, h, words); }, end() { P.destroy(); } };
}
export async function still(cut, shape, words) {
  const s = await loadScene(cut.scene), g = stage(cut, s, shape, words); try { g.frame(s.still); let b = await new Promise(r => g.cv.toBlob(r, 'image/webp', .9)); if (!b || b.type !== 'image/webp') b = await new Promise(r => g.cv.toBlob(r, 'image/jpeg', .92)); return b; } finally { g.end(); }
}
async function pick(w, h) {
  if (typeof VideoEncoder === 'undefined') return null; const base = { width: w, height: h, framerate: FPS, bitrate: Math.round(w * h * 4.4), latencyMode: 'quality' };
  for (const c of [{ codec: 'avc1.640028', avc: { format: 'avc' } }, { codec: 'avc1.4d0028', avc: { format: 'avc' } }, { codec: 'avc1.42e028', avc: { format: 'avc' } }, { codec: 'vp09.00.40.08' }]) { try { const r = await VideoEncoder.isConfigSupported({ ...base, ...c }); if (r.supported) return { ...base, ...c }; } catch (e) { /* next */ } } return null;
}
export const canClip = () => typeof VideoEncoder !== 'undefined' || (typeof MediaRecorder !== 'undefined' && !!HTMLCanvasElement.prototype.captureStream);
/* -> { blob, ext, seconds } ; onStep(0..1); signal aborts */
export async function clip(cut, shape, words, { onStep = () => {}, signal } = {}) {
  const s = await loadScene(cut.scene), cfg = await pick(shape.w, shape.h), n = Math.round(s.loop * FPS), g = stage(cut, s, shape, words); const stop = () => { if (signal && signal.aborted) throw new DOMException('stopped', 'AbortError'); };
  try {
    if (cfg) {
      const samples = []; let desc = null, bad = null; const enc = new VideoEncoder({ error: e => { bad = e; }, output: (c, m) => { const d = new Uint8Array(c.byteLength); c.copyTo(d); samples.push({ data: d, key: c.type === 'key' }); if (m && m.decoderConfig && m.decoderConfig.description) desc = new Uint8Array(m.decoderConfig.description.buffer || m.decoderConfig.description, m.decoderConfig.description.byteOffset || 0, m.decoderConfig.description.byteLength); } }); enc.configure(cfg);
      try { for (let i = 0; i < n; i++) { stop(); if (bad) throw bad; g.frame(i / n); const f = new VideoFrame(g.cv, { timestamp: Math.round(i * 1e6 / FPS), duration: Math.round(1e6 / FPS) }); enc.encode(f, { keyFrame: i % 60 === 0 }); f.close(); while (enc.encodeQueueSize > 4) await new Promise(r => setTimeout(r, 4)); if (i % 3 === 0) { onStep(i / n); await new Promise(r => setTimeout(r, 0)); } } await enc.flush(); if (bad) throw bad; } finally { if (enc.state !== 'closed') enc.close(); }
      return { blob: new Blob([writeMp4({ width: shape.w, height: shape.h, fps: FPS, codec: cfg.codec, description: desc, samples })], { type: 'video/mp4' }), ext: 'mp4', seconds: s.loop, codec: cfg.codec };
    }
    /* no frame encoder: record one loop in real time */
    if (!canClip()) throw new Error('This browser cannot save video. Save a still instead.');
    g.frame(0); const type = ['video/mp4', 'video/webm;codecs=vp9', 'video/webm'].find(t => MediaRecorder.isTypeSupported(t)), st = g.cv.captureStream(FPS), rec = new MediaRecorder(st, { mimeType: type, videoBitsPerSecond: 9e6 }), parts = []; rec.ondataavailable = e => e.data.size && parts.push(e.data);
    const done = new Promise((r, j) => { rec.onstop = r; rec.onerror = j; }); rec.start(500); const t0 = performance.now(); try { for (;;) { stop(); const t = (performance.now() - t0) / 1000; if (t >= s.loop) break; g.frame(t / s.loop); onStep(t / s.loop); await new Promise(requestAnimationFrame); } } finally { rec.stop(); } await done; const blob = new Blob(parts, { type: type.split(';')[0] }); return { blob, ext: blob.type.includes('mp4') ? 'mp4' : 'webm', seconds: s.loop, codec: type };
  } finally { g.end(); }
}
/* iPhone: the share sheet ("Save Video" puts it in Photos). Anywhere else: a download. */
export async function hand(blob, name) {
  const f = new File([blob], name, { type: blob.type }); if (navigator.canShare && navigator.canShare({ files: [f] }) && matchMedia('(pointer: coarse)').matches) { try { await navigator.share({ files: [f] }); return 'shared'; } catch (e) { if (e.name === 'AbortError') return 'closed'; } }
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); return 'saved';
}
