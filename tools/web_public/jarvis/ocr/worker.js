// The reader's own thread (tesseract.js-core 7.0.0, Apache-2.0: core.js + core.wasm; English: eng.gz). It gets a grey picture and gives the words back; it asks no other host and keeps nothing.
//   in   { id, load: true }   |   { id, grey: ArrayBuffer (1 byte a dot), w, h, psm }          out   { id, step }   |   { id, ok, tsv, angle, ms }   |   { id, error }
'use strict';
const STORE = 'jarvis-ocr-7.0.0';          // the three files stay on the phone, in their own box, so he reads without signal too
let api = null, M = null, loading = null;
async function file(name) {
  const url = new URL(name, self.location.href).href; let box = null; try { box = await caches.open(STORE); const had = await box.match(url); if (had) return await had.arrayBuffer(); } catch (e) { /* no box here (a private window): fetched each time */ }
  const r = await fetch(url); if (!r.ok) throw new Error('fetch ' + name + ' ' + r.status); const b = await r.arrayBuffer();
  if (box) try { await box.put(url, new Response(b.slice(0), { headers: { 'content-type': name === 'core.js' ? 'text/javascript' : 'application/octet-stream' } })); } catch (e) { /* storage full: fetched again next time */ }
  return b;
}
async function unzip(b) { const u = new Uint8Array(b); if (u[0] !== 31 || u[1] !== 139) return u; return new Uint8Array(await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); }
async function load() {
  const [js, wasm, eng] = await Promise.all([file('core.js'), file('core.wasm'), file('eng.gz').then(unzip)]), u = URL.createObjectURL(new Blob([js], { type: 'text/javascript' }));
  try { importScripts(u); } finally { URL.revokeObjectURL(u); }
  M = await self.TesseractCore({ wasmBinary: wasm, print() {}, printErr() {} }); M.FS.writeFile('eng.traineddata', eng);
  const a = new M.TessBaseAPI(); if (a.Init(null, 'eng', 1, undefined) === -1) throw new Error('init'); a.SetVariable('preserve_interword_spaces', '1'); a.SetVariable('user_defined_dpi', '200'); api = a;
}
const ready = () => loading || (loading = load().catch((e) => { loading = null; throw e; }));
function put(grey, w, h, angle) { const head = new TextEncoder().encode(`P5\n${w} ${h}\n255\n`), u = new Uint8Array(head.length + grey.length); u.set(head); u.set(grey, head.length); M.FS.writeFile('/input', u); if (api.SetImageFile(1, angle) === 1) throw new Error('image'); M.FS.unlink('/input'); }
const wordsOf = (tsv) => tsv.split('\n').map((l) => l.split('\t')).filter((c) => c[0] === '5' && /[A-Za-z0-9]/.test(c[11] || '')).map((c) => ({ x: +c[6], y: +c[7], w: +c[8], h: +c[9], conf: +c[10], t: c[11] }));
const worth = (tsv) => wordsOf(tsv).reduce((a, w) => a + (w.conf > 50 ? w.conf * Math.min(8, w.t.length) : 0), 0);
/** the part of the picture with the writing: words that stand near each other are one group, the group with the most sure letters is the paper */
function around(tsv, W, H) {
  const A = wordsOf(tsv).filter((w) => w.conf >= 30), sure = (w) => (w.conf >= 80 && w.t.length > 2 ? w.t.length : 0), S = A.filter(sure); if (S.length < 2) return null;
  const hs = S.map((w) => w.h).sort((a, b) => a - b), m = hs[hs.length >> 1], L = A.filter((w) => w.h < m * 4 && w.h > m * .25), G = []; if (!L.length || L.length > 1500) return null;
  const gx = (a, b) => Math.max(a.x - b.x - b.w, b.x - a.x - a.w), gy = (a, b) => Math.max(a.y - b.y - b.h, b.y - a.y - a.h), left = new Set(L), price = (w) => /\d/.test(w.t);
  // a sure word joins from further away than a weak one; a number on the same line joins from anywhere (the amounts at the right edge of a bill)
  const near = (a, w) => (sure(w) ? gx(a, w) < m * 10 && gy(a, w) < m * 5 : gx(a, w) < m * 2.5 && gy(a, w) < m * .5) || (price(w) && w.conf > 40 && Math.abs(a.y + a.h / 2 - w.y - w.h / 2) < m * .8);
  for (const s of L) { if (!left.has(s) || !sure(s)) continue; left.delete(s); const g = [s]; for (let i = 0; i < g.length; i++) for (const w of left) if (near(g[i], w)) { left.delete(w); g.push(w); } G.push({ g, n: g.reduce((a, w) => a + sure(w), 0) }); }
  const top = Math.max(...G.map((x) => x.n)), K = G.filter((x) => x.n >= top * .25).flatMap((x) => x.g), x = Math.max(0, Math.min(...K.map((w) => w.x)) - m), y = Math.max(0, Math.min(...K.map((w) => w.y)) - m), r = Math.min(W, Math.max(...K.map((w) => w.x + w.w)) + m), b = Math.min(H, Math.max(...K.map((w) => w.y + w.h)) + m);
  return { x: Math.round(x), y: Math.round(y), w: Math.round(r - x), h: Math.round(b - y) };
}
const inside = (tsv, b) => tsv.split('\n').filter((l) => { const c = l.split('\t'), x = +c[6] + c[8] / 2, y = +c[7] + c[9] / 2; return x > b.x && x < b.x + b.w && y > b.y && y < b.y + b.h; }).join('\n');
/** how crooked the writing is, when the reader's own measure said "straight": the slope at which the dark dots of that part fall into the sharpest rows */
function tilt(grey, W, b) {
  const X = [], Y = [], st = Math.max(1, Math.floor(Math.sqrt(b.w * b.h / 250000))); for (let y = b.y; y < b.y + b.h; y += st) for (let x = b.x; x < b.x + b.w; x += st) if (grey[y * W + x] < 130) { X.push((x - b.x) / st); Y.push((y - b.y) / st); } if (X.length < 300) return 0;
  const score = (v) => { const R = new Float64Array(Math.ceil((b.h + b.w * .4) / st) + 4), off = v > 0 ? v * b.w / st : 0; for (let i = 0; i < X.length; i++) R[Math.round(Y[i] - v * X[i] + off)]++; let s = 0; for (const r of R) s += r * r; return s; };
  let best = 0, top = score(0) * 1.05; for (let v = -.12; v <= .1201; v += .006) { const s = score(v); if (s > top) { top = s; best = v; } } for (const d of [-.003, .003]) { const s = score(best + d); if (best && s > top) { top = s; best += d; } } return best;
}
self.onmessage = async (e) => {
  const d = e.data || {}, t0 = Date.now();
  try {
    await ready(); if (d.load) { self.postMessage({ id: d.id, ok: true, ms: Date.now() - t0 }); return; }
    self.postMessage({ id: d.id, step: 'read' }); const grey = new Uint8Array(d.grey); let angle = 0;
    api.SetVariable('tessedit_pageseg_mode', '3'); put(grey, d.w, d.h, 0); api.FindLines(); angle = api.GetGradient ? api.GetGradient() : api.GetAngle(); if (!(Math.abs(angle) >= 0.005 && Math.abs(angle) < 0.6)) angle = 0;
    // first look: where are words at all (a table, a hand, the edge of the paper are not). Second look: that part only, line by line, so the price at the far right stays on its line
    const look = (mode, box) => { api.SetVariable('tessedit_pageseg_mode', String(mode)); if (box) api.SetRectangle(box.x, box.y, box.w, box.h); api.Recognize(null); return api.GetTSVText(0); };
    put(grey, d.w, d.h, angle); let first = look(11), box = around(first, d.w, d.h); if (!angle && box) { const v = tilt(grey, d.w, box); if (Math.abs(v) > .01) { angle = -v; put(grey, d.w, d.h, angle); first = look(11); box = around(first, d.w, d.h); } } let tsv = first, how = 11;
    if (box) { const second = look(6, box); if (worth(second) > worth(inside(first, box)) * .8) { tsv = second; how = 6; } else tsv = inside(first, box); } api.Clear();
    self.postMessage({ id: d.id, ok: true, tsv, other: how === 6 ? first : '', angle, how, box, ms: Date.now() - t0 });
  } catch (x) { self.postMessage({ id: d.id, error: String((x && x.message) || x).slice(0, 200) }); }
};
