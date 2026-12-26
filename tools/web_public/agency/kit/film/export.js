/* Turns a cut into a file on this phone: an exact-loop mp4 (the phone's own encoder), or a still picture. Nothing is uploaded. */
import { createPainter, loadScene, branded } from './film.js?v=1';
import { writeMp4 } from './mp4.js?v=1';

export const SHAPES = { reel: { name: 'Reel or story', w: 1080, h: 1920 }, post: { name: 'Post', w: 1080, h: 1350 }, square: { name: 'Square', w: 1080, h: 1080 }, wide: { name: 'Website or YouTube', w: 1920, h: 1080 } };
const FPS = 30, FONT = '-apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, Helvetica, Arial, sans-serif';

export function lines(cx, text, max) { const out = []; let l = ''; for (const w of text.split(/\s+/).filter(Boolean)) { const t = l ? l + ' ' + w : w; if (l && cx.measureText(t).width > max) { out.push(l); l = w; } else l = t; } if (l) out.push(l); return out; }
/* the same number of lines, evened out, so no word is left alone on the last one */
function even(cx, text, max) { let best = lines(cx, text, max), lo = max * .4, hi = max; for (let i = 0; i < 9; i++) { const mid = (lo + hi) / 2, l = lines(cx, text, mid); if (l.length === best.length && l.every(x => cx.measureText(x).width <= mid)) { best = l; hi = mid; } else lo = mid; } return best; }
/* the words, drawn like the site draws them: business name, headline, one line, inside the safe area of a reel */
export function drawWords(cx, w, h, words) {
  if (!words || !(words.head || words.name)) return; const wide = w > h * 1.15, tall = h > w * 1.6, u = Math.min(w, h), x = wide ? w * .06 : u * .075, max = wide ? w * .40 : w - x * 2; cx.save(); cx.fillStyle = '#fff'; cx.textBaseline = 'alphabetic';
  let fs = Math.round(u * (wide ? .092 : .104)), ls; do { cx.font = `700 ${fs}px ${FONT}`; try { cx.letterSpacing = `${-fs * .022}px`; } catch (e) { /* older phones */ } ls = lines(cx, words.head || '', max); fs -= 4; } while (fs > u * .05 && (ls.length > (wide ? 4 : 3) || ls.some(l => cx.measureText(l).width > max))); fs += 4;
  let y = wide ? h / 2 - (ls.length * fs * 1.06) / 2 : tall ? h * .135 : h * .085; const nm = Math.round(u * .034);
  if (words.name) { cx.font = `600 ${nm}px ${FONT}`; try { cx.letterSpacing = '0px'; } catch (e) { /* */ } cx.globalAlpha = .86; cx.fillText(words.name, x, y, max); cx.globalAlpha = 1; } y += fs * (words.name || !wide ? 1.28 : .72);
  cx.font = `700 ${fs}px ${FONT}`; try { cx.letterSpacing = `${-fs * .022}px`; } catch (e) { /* */ } for (const l of even(cx, words.head || '', max)) { cx.fillText(l, x, y); y += fs * 1.06; }
  if (words.line) { cx.font = `400 ${Math.round(u * .037)}px ${FONT}`; try { cx.letterSpacing = '0px'; } catch (e) { /* */ } cx.globalAlpha = .86; y += u * .012; for (const l of even(cx, words.line, max * .96).slice(0, 3)) { cx.fillText(l, x, y); y += u * .053; } } cx.restore();
}
function stage(cut, scene, shape, words) {
  const { w, h } = shape, gl = document.createElement('canvas'); gl.width = w; gl.height = h; const P = createPainter(gl); if (!P) throw new Error('This browser cannot draw films.');
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const cx = cv.getContext('2d', { alpha: false }); const calm = !!(words && (words.head || words.name));
  return { cv, frame(p) { if (!P.draw(scene, scene.looks[cut.look], p, { calm, samples: 4, zoom: cut.zoom, x: cut.x, y: cut.y, color: cut.color })) throw new Error('The graphics chip was busy. Try again.'); cx.drawImage(gl, 0, 0); drawWords(cx, w, h, words); }, end() { P.destroy(); } };
}
export async function still(cut, shape, words) {
  const s = await loadScene(cut.scene), g = stage(cut, s, shape, words); try { g.frame(s.still); let b = shape.w > shape.h ? await new Promise(r => g.cv.toBlob(r, 'image/webp', .9)) : null;   /* a website wants webp, a post wants jpg */ if (!b || b.type !== 'image/webp') b = await new Promise(r => g.cv.toBlob(r, 'image/jpeg', .92)); return b; } finally { g.end(); }
}
async function pick(w, h) {
  if (typeof VideoEncoder === 'undefined') return null; const base = { width: w, height: h, framerate: FPS, bitrate: Math.round(w * h * 4.4), latencyMode: 'quality' };
  for (const c of [{ codec: 'avc1.640028', avc: { format: 'avc' } }, { codec: 'avc1.4d0028', avc: { format: 'avc' } }, { codec: 'avc1.42e028', avc: { format: 'avc' } }, { codec: 'vp09.00.40.08' }]) { try { const r = await VideoEncoder.isConfigSupported({ ...base, ...c }); if (r.supported) return { ...base, ...c }; } catch (e) { /* next */ } } return null;
}
export const canClip = () => typeof VideoEncoder !== 'undefined' || (typeof MediaRecorder !== 'undefined' && !!HTMLCanvasElement.prototype.captureStream);
/* draws frame i of n into cv and gets a file back: { blob, ext, seconds, codec } ; onStep(0..1); signal aborts */
async function encode(cv, n, draw, { onStep = () => {}, signal } = {}) {
  const cfg = await pick(cv.width, cv.height), seconds = n / FPS, stop = () => { if (signal && signal.aborted) throw new DOMException('stopped', 'AbortError'); };
  if (cfg) {
    const samples = []; let desc = null, color = null, bad = null; const enc = new VideoEncoder({ error: e => { bad = e; }, output: (c, m) => { const d = new Uint8Array(c.byteLength), k = m && m.decoderConfig && m.decoderConfig.description; c.copyTo(d); if (m && m.decoderConfig && m.decoderConfig.colorSpace) color = m.decoderConfig.colorSpace; samples.push({ data: d, key: c.type === 'key' }); if (k) desc = ArrayBuffer.isView(k) ? new Uint8Array(k.buffer, k.byteOffset, k.byteLength).slice() : new Uint8Array(k).slice(); } }); enc.configure(cfg);
    try { for (let i = 0; i < n; i++) { stop(); if (bad) throw bad; draw(i / FPS, i / n); const f = new VideoFrame(cv, { timestamp: Math.round(i * 1e6 / FPS), duration: Math.round(1e6 / FPS) }); enc.encode(f, { keyFrame: i % 60 === 0 }); f.close(); while (enc.encodeQueueSize > 4 && !bad) await new Promise(r => setTimeout(r, 4)); if (i % 3 === 0) { onStep(i / n); await new Promise(r => setTimeout(r, 0)); } } await enc.flush(); if (bad) throw bad; } finally { if (enc.state !== 'closed') enc.close(); }
    return { blob: new Blob([writeMp4({ width: cv.width, height: cv.height, fps: FPS, codec: cfg.codec, description: desc, color, samples })], { type: 'video/mp4' }), ext: 'mp4', seconds, codec: cfg.codec };
  }
  /* no frame encoder: record it once in real time */
  if (!canClip()) throw new Error('This browser cannot save video. Save a picture instead.');
  draw(0, 0); const type = ['video/mp4', 'video/webm;codecs=vp9', 'video/webm'].find(t => MediaRecorder.isTypeSupported(t)), rec = new MediaRecorder(cv.captureStream(FPS), { mimeType: type, videoBitsPerSecond: 9e6 }), parts = []; rec.ondataavailable = e => e.data.size && parts.push(e.data);
  const done = new Promise((r, j) => { rec.onstop = r; rec.onerror = j; }); rec.start(500); const t0 = performance.now(); try { for (;;) { stop(); const t = (performance.now() - t0) / 1000; if (t >= seconds) break; draw(t, t / seconds); onStep(t / seconds); await new Promise(requestAnimationFrame); } } finally { rec.stop(); } await done; const blob = new Blob(parts, { type: type.split(';')[0] }); return { blob, ext: blob.type.includes('mp4') ? 'mp4' : 'webm', seconds, codec: type };
}
/* one cut, one perfect loop */
export async function clip(cut, shape, words, opt) {
  const s = await loadScene(cut.scene), g = stage(cut, s, shape, words); try { return await encode(g.cv, Math.round(s.loop * FPS), (t, p) => g.frame(p), opt); } finally { g.end(); }
}

/* THE REEL: three cuts, three headlines, then a card with the name and how to reach them. 15 seconds. Used for the preview and for the file. */
const SHOT = 4, CARD = 3, FADE = .4; export const REEL = SHOT * 3 + CARD; const soft = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
export async function reel(cuts, heads, end, w, h, samples = 1) {
  const list = await Promise.all(cuts.map(async c => ({ c, s: await loadScene(c.scene) }))), gl = document.createElement('canvas'); gl.width = w; gl.height = h; const P = createPainter(gl); if (!P) throw new Error('This browser cannot draw films.'); const layer = document.createElement('canvas'); layer.width = w; layer.height = h; const lx = layer.getContext('2d'), flat = branded(list[0].s, list[0].s.looks[list[0].c.look], list[0].c.color).c[0];
  const shot = (cx, i, t, a) => { const { c, s } = list[i], here = t - i * SHOT; if (!P.draw(s, s.looks[c.look], s.still + (here - SHOT * .4) / s.loop, { calm: true, samples, zoom: c.zoom * (1 + .02 * here), x: c.x, y: c.y, color: c.color })) throw new Error('The graphics chip was busy. Try again.'); cx.globalAlpha = a; cx.drawImage(gl, 0, 0); cx.globalAlpha = 1;
    const k = soft((here - .15) / .35) * (1 - soft((here - SHOT) / .2)); lx.clearRect(0, 0, w, h); drawWords(lx, w, h, { head: heads[i], name: end.name }); cx.globalAlpha = k * a; cx.drawImage(layer, 0, (1 - soft((here - .15) / .35)) * h * .008); cx.globalAlpha = 1; };
  const card = (cx, t) => { const here = t - SHOT * 3, a = soft(here / FADE), u = Math.min(w, h), x = w > h * 1.15 ? w * .06 : u * .075, max = w - x * 2; cx.globalAlpha = a; cx.fillStyle = '#0b0d10'; cx.fillRect(0, 0, w, h); cx.fillStyle = flat; cx.globalAlpha = a * .55; cx.fillRect(0, 0, w, h); cx.globalAlpha = a * soft((here - .2) / .35); cx.fillStyle = '#fff'; cx.textBaseline = 'alphabetic'; const big = end.name || heads[0]; let fs = u * .13, ls; do { cx.font = `700 ${fs}px ${FONT}`; try { cx.letterSpacing = `${-fs * .025}px`; } catch (e) { /* */ } ls = lines(cx, big, max); fs -= 4; } while (fs > u * .05 && (ls.length > 3 || ls.some(l => cx.measureText(l).width > max))); fs += 4; let y = h * .46 - (ls.length - 1) * fs * .53; for (const l of ls) { cx.fillText(l, x, y); y += fs * 1.06; }
    try { cx.letterSpacing = '0px'; } catch (e) { /* */ } cx.font = `600 ${u * .048}px ${FONT}`; for (const l of [end.cta, end.reach].filter(Boolean)) { y += u * .018; cx.fillText(l, x, y, max); y += u * .05; } cx.globalAlpha = 1; };
  return { draw(cx, t) { const i = Math.min(2, Math.floor(t / SHOT)); if (t < SHOT * 3 + FADE) { const into = t - i * SHOT; if (i > 0 && into < FADE && t < SHOT * 3) { shot(cx, i - 1, t, 1); shot(cx, i, t, soft(into / FADE)); } else shot(cx, i, t, 1); } if (t >= SHOT * 3) card(cx, t); }, end() { P.destroy(); } };
}
export async function reelClip(cuts, heads, end, shape, opt) {
  const cv = document.createElement('canvas'); cv.width = shape.w; cv.height = shape.h; const cx = cv.getContext('2d', { alpha: false }), r = await reel(cuts, heads, end, shape.w, shape.h, 2); try { return await encode(cv, REEL * FPS, t => r.draw(cx, t), opt); } finally { r.end(); }
}
/* iPhone: the share sheet ("Save Video" puts it in Photos). Anywhere else: a download. */
export async function hand(...list) {   /* [blob, name] pairs */
  const files = list.map(([b, n]) => new File([b], n, { type: b.type })); if (navigator.canShare && navigator.canShare({ files }) && matchMedia('(pointer: coarse)').matches) { try { await navigator.share({ files }); return 'shared'; } catch (e) { if (e.name === 'AbortError') return 'closed'; } }
  for (const f of files) { const a = document.createElement('a'); a.href = URL.createObjectURL(f); a.download = f.name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); if (files.length > 1) await new Promise(r => setTimeout(r, 250)); } return 'saved';
}
