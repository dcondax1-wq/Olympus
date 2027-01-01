// READS THE WORDS IN A PICTURE, ON THE PHONE (EYES, 2027-01-01). No picture and no word leaves the page: the work is done by ./worker.js with three files of our own site
// (5.9 MB, about 4.1 MB on the way), fetched the first time he shows a picture with words, kept on the phone after that.
//   await read(source, { onStep, edge }) -> { text, lines: [{ text, conf, x, y, w, h, words }], conf, words, ms, angle }      source = File, Blob, { jpeg } (base64) or a canvas
//   await warm()       the files, before he needs them (never by itself: only after he touched the camera)          rest()   gives the memory back
// Throws an Error whose .plain is a sentence. Pure parts for the tests: fromTsv, clean.
const plainErr = (plain, why) => Object.assign(new Error(why || plain), { plain });
export const EDGE = 2400, WAIT = 90000;
let W = null, seq = 0, idle = 0; const open = new Map();
export const can = () => typeof Worker === 'function' && typeof WebAssembly === 'object' && typeof DecompressionStream === 'function';
function worker() {
  if (W) return W; W = new Worker(new URL('./worker.js?v=1', import.meta.url));
  W.onmessage = (e) => { const d = e.data || {}, o = open.get(d.id); if (!o) return; if (d.step) { if (o.step) o.step(d.step); return; } open.delete(d.id); clearTimeout(o.t); if (d.error) o.bad(new Error(d.error)); else o.ok(d); };
  W.onerror = (e) => { for (const o of open.values()) { clearTimeout(o.t); o.bad(new Error(String((e && e.message) || 'worker'))); } open.clear(); rest(); }; return W;
}
function call(msg, move, step) { clearTimeout(idle); return new Promise((ok, bad) => { const id = ++seq, t = setTimeout(() => { open.delete(id); rest(); bad(new Error('slow')); }, WAIT); open.set(id, { ok, bad, step, t }); worker().postMessage({ id, ...msg }, move || []); }).finally(() => { clearTimeout(idle); idle = setTimeout(rest, 120000); if (idle.unref) idle.unref(); }); }
export function rest() { if (W) { W.terminate(); W = null; } }
export const warm = () => (can() ? call({ load: true }).catch(() => null) : Promise.resolve(null));

async function bitmap(src) {
  if (src && src.getContext) return src; const b = src instanceof Blob ? src : await (await fetch('data:image/jpeg;base64,' + src.jpeg)).blob();
  return new Promise((ok, bad) => { const u = URL.createObjectURL(b), i = new Image(); i.onload = () => { ok(i); setTimeout(() => URL.revokeObjectURL(u), 1000); }; i.onerror = () => { URL.revokeObjectURL(u); bad(new Error('decode')); }; i.src = u; });
}
/** grey, as big as the reader likes it, and light paper with dark words: shade (a lamp, a hand) is taken out, a dark screen is turned round */
export function clean(px, w, h) {
  const n = w * h, g = new Uint8ClampedArray(n); for (let i = 0, j = 0; i < n; i++, j += 4) g[i] = (px[j] * 299 + px[j + 1] * 587 + px[j + 2] * 114) / 1000;
  const S = Math.max(16, Math.round(Math.max(w, h) / 48)), gw = Math.ceil(w / S), gh = Math.ceil(h / S); let hi = new Float32Array(gw * gh), lo = new Float32Array(gw * gh), sum = 0;
  for (let y = 0; y < gh; y++) for (let x = 0; x < gw; x++) { const c = new Uint32Array(256); let k = 0; for (let b = y * S; b < Math.min(h, y * S + S); b += 2) for (let a = x * S; a < Math.min(w, x * S + S); a += 2) { c[g[b * w + a]]++; k++; } let q = 0, v = 255; for (; v > 0 && q < k * .15; v--) q += c[v]; hi[y * gw + x] = v; q = 0; for (v = 0; v < 255 && q < k * .15; v++) q += c[v]; lo[y * gw + x] = v; sum += (hi[y * gw + x] + lo[y * gw + x]) / 2; }
  const dark = sum / (gw * gh) < 105; if (dark) { for (let i = 0; i < n; i++) g[i] = 255 - g[i]; const t = hi.map((v) => 255 - v); hi = lo.map((v) => 255 - v); lo = t; }
  // the paper's own light: the brightest of the squares around, smoothed
  const near = (A, f) => { const B = new Float32Array(A.length); for (let y = 0; y < gh; y++) for (let x = 0; x < gw; x++) { let v = A[y * gw + x]; for (let b = Math.max(0, y - 1); b <= Math.min(gh - 1, y + 1); b++) for (let a = Math.max(0, x - 1); a <= Math.min(gw - 1, x + 1); a++) v = f(v, A[b * gw + a]); B[y * gw + x] = v; } return B; };
  const avg = (A) => { const B = new Float32Array(A.length); for (let y = 0; y < gh; y++) for (let x = 0; x < gw; x++) { let s = 0, k = 0; for (let b = Math.max(0, y - 1); b <= Math.min(gh - 1, y + 1); b++) for (let a = Math.max(0, x - 1); a <= Math.min(gw - 1, x + 1); a++) { s += A[b * gw + a]; k++; } B[y * gw + x] = s / k; } return B; };
  const all = [...hi].sort((a, b) => a - b)[Math.floor(hi.length * .95)], floor = Math.max(40, all * .45), P = avg(near(hi, Math.max)), out = new Uint8Array(n);
  for (let y = 0; y < h; y++) { const fy = Math.min(gh - 1, Math.max(0, y / S - .5)), y0 = Math.floor(fy), y1 = Math.min(gh - 1, y0 + 1), ty = fy - y0; for (let x = 0; x < w; x++) { const fx = Math.min(gw - 1, Math.max(0, x / S - .5)), x0 = Math.floor(fx), x1 = Math.min(gw - 1, x0 + 1), tx = fx - x0, p = (P[y0 * gw + x0] * (1 - tx) + P[y0 * gw + x1] * tx) * (1 - ty) + (P[y1 * gw + x0] * (1 - tx) + P[y1 * gw + x1] * tx) * ty, v = g[y * w + x] * 250 / Math.max(floor, p); out[y * w + x] = v > 255 ? 255 : v; } }
  return { grey: out, dark };
}
/** the edge of the paper read as a letter: one weak sign, alone, far from the rest of its line */
function ends(W, h) { const L = W.slice(), odd = (a) => a.conf < 75 && !/^[$]?\d+[.,]\d\d$/.test(a.t) && a.t.replace(/[^A-Za-z0-9]/g, '').length < 3; while (L.length > 1 && odd(L[0]) && L[1].x - L[0].x - L[0].w > h * .9) L.shift(); while (L.length > 1 && odd(L[L.length - 1]) && L[L.length - 1].x - L[L.length - 2].x - L[L.length - 2].w > h * .9) L.pop(); return L; }
export function fromTsv(tsv) {
  const L = new Map(); for (const r of String(tsv || '').split('\n')) { const c = r.split('\t'); if (c[0] !== '5') continue; const t = c.slice(11).join(' ').trim(), conf = +c[10]; if (!t || conf < 0) continue; const k = c.slice(1, 5).join('.'); if (!L.has(k)) L.set(k, []); L.get(k).push({ t, conf, x: +c[6], y: +c[7], w: +c[8], h: +c[9] }); }
  // words on one height are one line for a person, whatever block the reader put them in ("Total due" left, "$84.20" far right)
  const parts = [...L.values()].map((W) => { const x = Math.min(...W.map((a) => a.x)), y = Math.min(...W.map((a) => a.y)); return { W, x, y, w: Math.max(...W.map((a) => a.x + a.w)) - x, h: Math.max(...W.map((a) => a.y + a.h)) - y }; }).filter((l) => l.W.some((a) => a.conf >= 30 && /[A-Za-z0-9]/.test(a.t))).sort((a, b) => a.y + a.h / 2 - b.y - b.h / 2), rows = [];
  for (const p of parts) { const m = p.y + p.h / 2, r = rows.find((q) => Math.abs(q.m - m) < Math.min(q.h, p.h) * .5 && Math.max(q.h, p.h) < Math.min(q.h, p.h) * 2.4 && q.P.every((o) => o.x + o.w <= p.x + 4 || p.x + p.w <= o.x + 4)); if (r) r.P.push(p); else rows.push({ m, h: p.h, P: [p] }); }
  const lines = rows.sort((a, b) => a.m - b.m).map((r) => { const P = r.P.sort((a, b) => a.x - b.x), W = ends(P.flatMap((p) => p.W).filter((a) => a.conf >= 18 || /\d/.test(a.t)), r.h), x = W.length ? W[0].x : P[0].x, y = Math.min(...P.map((p) => p.y)); let s = ''; W.forEach((a, i) => { const gap = i ? a.x - W[i - 1].x - W[i - 1].w : 0; s += (i ? (gap > r.h * 1.8 ? '   ' : ' ') : '') + a.t; }); return { text: s.replace(/[|¦]/g, (m) => (m === '|' ? '|' : ' ')).trim(), conf: W.length ? W.reduce((a, b) => a + b.conf, 0) / W.length : 0, x, y, w: Math.max(...P.map((p) => p.x + p.w)) - x, h: r.h, words: W.map((a) => ({ text: a.t, conf: a.conf })) }; }).filter((l) => l.text);
  const all = lines.flatMap((l) => l.words); return { text: lines.map((l) => l.text).join('\n'), lines, words: all.length, conf: all.length ? all.reduce((a, b) => a + b.conf, 0) / all.length : 0 };
}
export async function read(src, o = {}) {
  if (!can()) throw plainErr('This phone is too old for me to read pictures on it. An update of the iPhone fixes that.', 'old'); const t0 = Date.now(), step = o.onStep || (() => {});
  step('Getting a closer look'); let im; try { im = await bitmap(src); } catch (e) { throw plainErr('I could not open that picture. Try a screenshot of it.', 'decode'); }
  const w0 = im.naturalWidth || im.width, h0 = im.naturalHeight || im.height, big = Math.max(w0, h0), k = Math.min((o.edge || EDGE) / big, big < 1000 ? 2 : big < 1500 ? 1.5 : 1), w = Math.max(1, Math.round(w0 * k)), h = Math.max(1, Math.round(h0 * k)), c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d', { willReadFrequently: true }); g.fillStyle = '#fff'; g.fillRect(0, 0, w, h); g.imageSmoothingQuality = 'high'; g.drawImage(im, 0, 0, w, h); const { grey, dark } = clean(g.getImageData(0, 0, w, h).data, w, h); c.width = c.height = 0;
  let r; try { r = await call({ grey: grey.buffer, w, h }, [grey.buffer], () => step('Reading it, here on your phone')); } catch (e) { throw plainErr(/fetch|load|network/i.test(e.message) ? 'My reader is not on this phone yet, and there is no signal to get it. Once with signal, then it stays.' : e.message === 'slow' ? 'That picture took too long to read. Get closer, so only the part that matters is in it.' : 'I could not read that picture. Take it again, flat and close.', e.message); }
  return { ...fromTsv(r.tsv), how: r.how, box: r.box, ms: Date.now() - t0, angle: r.angle, dark, w, h };
}
