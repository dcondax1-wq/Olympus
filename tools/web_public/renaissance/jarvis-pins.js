/* PICTURES HE CAN POINT INTO (X01, X05; core/tools_point.py). jarvis-views.js loads this when an answer has pictures.
 *   pictures(r)   the pictures of a project, small first; a tap opens one
 *   shot(x)       one picture. "Mark a part", then draw a box with a finger or the mouse, or move it with the arrow keys (Shift: its size). The box and its colours go along with his next sentence,
 *                 "what is this" or "pin this part"; the picture itself goes nowhere
 *   found(r)      what he pinned, its box lit, beside the saved version of the page it belongs to */
const D = document, src = (id, full) => `/api/picture?id=${encodeURIComponent(id)}${full ? '&full=1' : ''}`;
const HUES = [[15, 'red'], [45, 'orange'], [70, 'yellow'], [165, 'green'], [195, 'teal'], [255, 'blue'], [290, 'purple'], [345, 'pink'], [361, 'red']];
/** one colour in a word, by the same rule as core/search.py */
export function hue(R, G, B) { const hi = Math.max(R, G, B), lo = Math.min(R, G, B), d = hi - lo; if (d < 25) return hi < 60 ? 'black' : lo > 200 ? 'white' : 'grey'; const u = 60 * (hi === R ? ((G - B) / d + 6) % 6 : hi === G ? (B - R) / d + 2 : (R - G) / d + 4); return HUES.find(([t]) => u < t)[1]; }
/** the strongest colours of a part of a picture */
function look(im, b) {
  try {
    const c = D.createElement('canvas'), n = 40; c.width = c.height = n; const x = c.getContext('2d', { willReadFrequently: true }); x.imageSmoothingEnabled = false; x.drawImage(im, b[0] * im.naturalWidth, b[1] * im.naturalHeight, Math.max(1, b[2] * im.naturalWidth), Math.max(1, b[3] * im.naturalHeight), 0, 0, n, n);
    const p = x.getImageData(0, 0, n, n).data, C = {}; for (let i = 0; i < p.length; i += 4) { const k = hue(p[i], p[i + 1], p[i + 2]); C[k] = (C[k] || 0) + 1; }
    const L = Object.entries(C).sort((a, z) => z[1] - a[1]).filter(([, k]) => k > n * n * .08).map(([k]) => k), own = L.filter((k) => !/^(white|black|grey)$/.test(k)); return own.length ? own.slice(0, 3) : L.slice(0, 2);
  } catch (e) { return []; }
}
const lay = (e, b) => { ['left', 'top', 'width', 'height'].forEach((k, i) => { e.style[k] = b[i] * 100 + '%'; }); e.hidden = false; };
function frame(K, x, box) {
  const f = K.el('div', 'pk'), im = K.el('img'), b = K.el('div', 'pk-b'); im.alt = x.title || 'Picture'; im.decoding = 'async'; im.src = src(x.id, true); b.hidden = !box; if (box) lay(b, box);
  im.addEventListener('error', () => { f.textContent = ''; f.append(K.el('p', 'bad', 'That picture is not there any more.')); }); f.append(im, b); return { f, im, b };
}
export async function shot(x, C, K) {
  const v = K.el('div', 'pk-v'), { f, im, b } = frame(K, x), G = (window.OSHAND && window.OSHAND.given) || {}, note = K.el('input'), form = K.el('div', 'pk-n'), mark = K.btn('Mark a part', () => set(mark.getAttribute('aria-pressed') !== 'true')); let on = false, at = null, box = null;
  mark.setAttribute('aria-pressed', 'false'); note.placeholder = 'What is it? For example: the booking button'; note.setAttribute('aria-label', 'What the marked part is'); note.maxLength = 140; form.hidden = true; f.setAttribute('role', 'group');
  const keep = () => { G.region = { file: x.id, box: box.map((n) => +n.toFixed(4)), look: look(im, box), at: Date.now() }; form.hidden = false; f.setAttribute('aria-label', `A box on ${x.title}, ${G.region.look.join(' and ') || 'no colour'}. Arrow keys move it, with Shift they change its size.`); };
  const set = (y) => { on = y; mark.setAttribute('aria-pressed', y ? 'true' : 'false'); f.dataset.on = y ? '1' : ''; f.tabIndex = y ? 0 : -1; if (y) { if (!box) { box = [.35, .4, .3, .2]; lay(b, box); keep(); } f.focus({ preventScroll: true }); } };
  const spot = (e) => { const r = im.getBoundingClientRect(); return [Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)), Math.min(1, Math.max(0, (e.clientY - r.top) / r.height))]; };
  f.addEventListener('pointerdown', (e) => { if (!on || e.button) return; e.preventDefault(); f.setPointerCapture(e.pointerId); at = spot(e); f.focus({ preventScroll: true }); });
  f.addEventListener('pointermove', (e) => { if (!at) return; const p = spot(e); box = [Math.min(at[0], p[0]), Math.min(at[1], p[1]), Math.max(.01, Math.abs(p[0] - at[0])), Math.max(.01, Math.abs(p[1] - at[1]))]; lay(b, box); });
  for (const n of ['pointerup', 'pointercancel']) f.addEventListener(n, () => { if (at) { at = null; if (box) keep(); } });
  f.addEventListener('keydown', (e) => { const m = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]; if (!on || !m) return; e.preventDefault(); e.stopPropagation(); const i = e.shiftKey ? 2 : 0, z = .02; for (const k of [0, 1]) box[i + k] = i ? Math.min(1 - box[k], Math.max(.02, box[2 + k] + m[k] * z)) : Math.min(1 - box[2 + k], Math.max(0, box[k] + m[k] * z)); lay(b, box); keep(); });
  const pin = K.act('Pin this part', () => { const t = note.value.trim(); if (G.region) G.region.at = Date.now(); return C.OS.say('Pin this part' + (t ? `: ${t}` : '')); }, 'pri'), ask = K.act('What is this?', () => { if (G.region) G.region.at = Date.now(); return C.OS.say('What is this'); });
  note.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); pin.click(); } }); form.append(note, K.row(pin, ask)); v.classList.add('v'); v.append(f, K.row(mark), form); return v;
}
export async function pictures(r, C, K) {
  const L = r.pictures || []; if (!L.length) return null; const v = K.pane(''), g = K.el('div', 'pk-g'), host = K.el('div');
  L.forEach((x) => { const b = K.btn('', async () => { const again = b.getAttribute('aria-expanded') === 'true'; g.querySelectorAll('button').forEach((y) => y.setAttribute('aria-expanded', 'false')); host.textContent = ''; if (again) return; b.setAttribute('aria-expanded', 'true'); host.append(await shot(x, C, K)); }, 'pk-t'); b.setAttribute('aria-expanded', 'false'); const gone = x.missing ? 'not in the folder any more' : x.cloud ? 'only in the cloud' : ''; if (gone) { b.disabled = true; b.append(K.el('small', '', `${x.title}: ${gone}`)); } else { const i = K.el('img'); i.loading = 'lazy'; i.alt = ''; i.src = x.small; b.append(i, K.el('small', '', x.title)); } g.append(b); });
  v.append(g, host); return v;
}
export async function found(r, C, K) {
  if (!r.pin) return null; const v = K.pane(''), two = K.el('div', 'pk-2'), p = r.pin; if (r.picture) { const a = K.el('figure'); a.append(frame(K, { id: p.file, title: r.picture.title }, r.picture.box).f, K.el('figcaption', '', `${p.title}${p.look.length ? `, ${p.look.join(' and ')}` : ''}. ${r.picture.title}`)); two.append(a); }
  else if (p.text) v.append(K.el('blockquote', 'pk-q', p.text));
  if (r.version) { const x = await C.OS.run('pages_compare', { site: r.version.site, a: r.version.rev, b: r.version.rev }); if (x.ok !== false && x.html) { const a = K.el('figure'), w = K.el('div', 'pk-p'), i = K.el('iframe'); i.setAttribute('sandbox', 'allow-same-origin'); i.tabIndex = -1; i.title = `${r.version.title}, version ${r.version.rev}`; i.srcdoc = x.html.b.replace(/<script\b[\s\S]*?<\/script>/gi, ''); w.append(i); const fit = () => { const k = w.clientWidth / 390; i.style.transform = `scale(${k})`; i.style.height = w.clientHeight / k + 'px'; }; new ResizeObserver(fit).observe(w); a.append(w, K.el('figcaption', '', `Version ${r.version.rev}, saved ${K.when(r.version.at)}`)); two.append(a); } }
  if (two.childElementCount) v.append(two); v.append(K.row(K.act('Take the pin away', async (b) => { const x = await C.OS.run('pin_drop', { what: p.id }); if (x.ok !== false) { b.remove(); two.remove(); } return x; })));
  const rest = (r.items || []).filter((x) => x.id !== p.id); if (rest.length) v.append(K.el('p', 'k', 'Also'), C.things(rest)); return v;
}
