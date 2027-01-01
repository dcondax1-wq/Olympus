/* JARVIS Deep, the small parts (2026-12-25): memory (only what he says to remember, in his own private corner of the page's database), photos
 * (made small on the device, so place and camera data never leave), voice (sentences in one reading) and the pictures of numbers. */
const arr = (x) => (Array.isArray(x) ? x : []);

/* ------------------------------------------------------------------ memory: data/users/<his id>/<auto id> = { text, t } */
const SECRET = /\b(pass(word|code|phrase)?|pin( code)?|api[- ]?key|secret key|cvv|ssn|social security|seed phrase|2fa|recovery code)\b.{0,30}\b(is|are|=|:)|\b(?:\d[ -]?){13,19}\b|\bsk-[a-z0-9-]{10,}|\b(?:pass(?:word|code|phrase)|pin(?: code)?|contrase(?:n|ñ)a)\b.{0,20}\d|\b(?:account (?:number|no\.?|#)|routing|iban|ssn|social security)\b\D{0,20}\d[\d -]{5,}/i;
/** "remember that ..." / "forget ..." typed by him; null = not a memory order */
export function memoryOrder(q) {
  const s = String(q || '').trim(); let m;
  if ((m = /^(?:hey |ok )?(?:jarvis,? )?(?:please )?remember(?: that| this:?|:)? (.{3,})$/is.exec(s)) && !/^(when|how|what|who|where|why|if|to )/i.test(m[1]) && !/\?$/.test(s)) return { add: m[1].trim().slice(0, 500) };
  if ((m = /^(?:jarvis,? )?(?:please )?forget (?:that |about |what i said about )?(.{3,})$/is.exec(s))) return /^(everything|all of it|it all)\W*$/i.test(m[1]) ? { all: true } : { drop: m[1].trim().replace(/[.!]$/, '') };
  if (/^what do you remember( about me)?\??$/i.test(s)) return { show: true };
  return null;
}
export function createMemory({ db, uid }) {
  const col = db && uid ? db.collection('data/users/' + uid) : null; let L = [];
  const within = (p) => Promise.race([p, new Promise((_, no) => setTimeout(() => no({ code: 'unavailable' }), 10000))]);
  async function load() { if (!col) return L; const s = await within(col.get()); L = arr(s.docs).filter((d) => d.exists && typeof (d.data() || {}).text === 'string').map((d) => ({ id: d.id, text: d.data().text, t: d.data().t || 0 })).sort((a, b) => b.t - a.t); return L; }
  return {
    ok: !!col, load, list: () => L,
    async add(text) {
      if (!col) throw new Error('Memory is not available in this view.'); if (SECRET.test(text)) throw new Error('That looks like a password, key or card number. I do not keep those.');
      if (L.length >= 200) throw new Error('Memory is full (200). Delete some first.');
      const same = L.find((x) => x.text.toLowerCase() === text.toLowerCase()); if (same) return same;
      const r = await within(col.add({ text, t: Date.now() })), x = { id: r.id, text, t: Date.now() }; L.unshift(x); return x;
    },
    async remove(id) { await within(col.doc(id).delete()); L = L.filter((x) => x.id !== id); },
    match(words) { const w = String(words).toLowerCase().match(/[a-z0-9$]{3,}/g) || []; return L.filter((x) => { const t = x.text.toLowerCase(), n = w.filter((y) => t.includes(y)).length; return w.length && n >= Math.ceil(w.length * 0.6); }); },
  };
}

/* ------------------------------------------------------------------ photos */
export async function shrinkPhoto(file, side) {
  const max = side || 1568, bmp = await createImageBitmap(file, { imageOrientation: 'from-image' }).catch(() => createImageBitmap(file)), k = Math.min(1, max / Math.max(bmp.width, bmp.height));
  const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(bmp.width * k)); c.height = Math.max(1, Math.round(bmp.height * k));
  const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(bmp, 0, 0, c.width, c.height); if (bmp.close) bmp.close();
  const b = await new Promise((ok) => c.toBlob(ok, 'image/jpeg', 0.86)); if (!b) throw new Error('This picture did not open.'); return b;
}

/* ------------------------------------------------------------------ voice */
/** an answer -> the lines of one reading: a sentence each, short ones joined, no marks */
export function speechLines(text) {
  const t = String(text || '').replace(/\*\*|__|`/g, '').replace(/^\s*[-*•]\s+/gm, '').replace(/https?:\/\/\S+/g, '').trim(), L = [];
  for (const p of t.split(/\n+/)) { let cur = ''; for (let i = 0; i < p.length; i++) { cur += p[i]; if ((/[.!?]/.test(p[i]) && (i + 1 >= p.length || p[i + 1] === ' ') && cur.trim().length > 24) || cur.length > 600) { L.push(cur.trim()); cur = ''; } } if (/[a-z0-9]/i.test(cur)) L.push(cur.trim()); }
  return L.filter((x) => /[a-z0-9]/i.test(x)).slice(0, 60);
}

/* ------------------------------------------------------------------ pictures of numbers (contract kinds, docs/JARVIS_FULL.md); text only, never markup */
const el = (t, c, s) => { const n = document.createElement(t); if (c) n.className = c; if (s != null) n.textContent = s; return n; };
export const fmt = (v, u) => { const a = Math.abs(v), s = a.toLocaleString('en-US', { maximumFractionDigits: a < 100 && a % 1 ? 2 : 0 }); return (v < 0 ? '-' : '') + (u === '$' ? '$' : '') + s + (u === '%' ? '%' : ''); };
export function draw(v) {
  const box = el('figure', 'viz'), D = v.data || {}, u = v.unit; box.append(el('figcaption', 'vt', v.title));
  const row = (label, value, w, cls) => { const r = el('div', 'vr' + (cls || '')); r.append(el('span', 'vl', label)); const b = el('span', 'vb'), f = el('i'); f.style.width = Math.max(1, Math.min(100, w)) + '%'; b.append(f); r.append(b, el('b', 'vn', value)); return r; };
  if (v.kind === 'bars' || v.kind === 'split' || v.kind === 'compare') {
    const I = v.kind === 'compare' ? arr(D.items).map((x) => [x.name, x.value]) : arr(D.items || D.parts), tot = v.kind === 'split' ? I.reduce((s, x) => s + Math.abs(x[1]), 0) : Math.max(...I.map((x) => Math.abs(x[1])));
    for (const [l, n] of I) box.append(row(l, fmt(n, u), tot ? 100 * Math.abs(n) / tot : 0, n < 0 ? ' neg' : ''));
  } else if (v.kind === 'path') {
    const lo = Math.min(D.start, D.now, D.floor == null ? D.start : D.floor), p = (x) => Math.max(0, Math.min(100, 100 * (x - lo) / ((D.goal - lo) || 1)));
    const t = el('div', 'vp'), f = el('i'), m = el('b'); f.style.width = p(D.now) + '%'; m.style.left = p(D.now) + '%'; t.append(f, m);
    const L = el('div', 'vk'); L.append(el('span', '', (D.floor != null ? 'Floor ' + fmt(D.floor, u) : 'Start ' + fmt(D.start, u))), el('b', '', 'Now ' + fmt(D.now, u)), el('span', '', 'Goal ' + fmt(D.goal, u))); box.append(t, L);
  } else if (v.kind === 'gauge') {
    box.append(row(D.words || 'Now', fmt(D.value, u), 100 * (D.value - D.min) / ((D.max - D.min) || 1))); const L = el('div', 'vk'); L.append(el('span', '', fmt(D.min, u)), el('span', '', fmt(D.max, u))); box.append(L);
  } else if (v.kind === 'line') {
    const P = arr(D.points), W = 320, H = 110, ys = P.map((x) => x[1]), a = Math.min(...ys), z = Math.max(...ys), NS = 'http://www.w3.org/2000/svg', s = document.createElementNS(NS, 'svg'), l = document.createElementNS(NS, 'polyline');
    s.setAttribute('viewBox', `0 0 ${W} ${H}`); s.setAttribute('role', 'img'); s.setAttribute('aria-label', `${v.title}: from ${fmt(ys[0], u)} to ${fmt(ys[ys.length - 1], u)}`); s.setAttribute('preserveAspectRatio', 'none');
    l.setAttribute('points', P.map((x, i) => `${(i / (P.length - 1) * W).toFixed(1)},${(H - 6 - (x[1] - a) / ((z - a) || 1) * (H - 12)).toFixed(1)}`).join(' ')); s.append(l);
    const L = el('div', 'vk'); L.append(el('span', '', `${P[0][0]}: ${fmt(ys[0], u)}`), el('b', '', `${P[P.length - 1][0]}: ${fmt(ys[ys.length - 1], u)}`)); box.append(s, L, el('div', 'vf', `Low ${fmt(a, u)}, high ${fmt(z, u)}`));
  } else if (v.kind === 'steps') { const o = el('ol', 'vs'); for (const x of arr(D.items)) o.append(el('li', '', x.t)); box.append(o); }
  if (v.from) box.append(el('div', 'vf', 'From ' + v.from)); return box;
}
/** plain words with "- " bullets and **bold** -> elements (nothing a model writes is ever markup) */
export function rich(node, text) {
  node.replaceChildren(); let ul = null;
  const put = (n, s) => { s.split(/(\*\*[^*]+\*\*)/).forEach((x) => { if (/^\*\*[^*]+\*\*$/.test(x)) n.append(el('strong', '', x.slice(2, -2))); else if (x) n.append(x); }); return n; };
  for (const l0 of String(text || '').split('\n')) { const l = l0.replace(/^#+\s+/, ''), b = /^\s*[-*•]\s+(.*)$/.exec(l); if (b) { if (!ul) { ul = el('ul'); node.append(ul); } ul.append(put(el('li'), b[1])); } else { ul = null; if (l.trim()) node.append(put(el('p'), l)); } }
  /* the first short sentence stands large, like the words in the room; the text itself is the same */
  const p = node.firstElementChild, m = p && p.tagName === 'P' && p.childNodes.length === 1 && /^(.{2,58}?[.!?])(\s+)(?=\S)/.exec(p.textContent), all = p && p.tagName === 'P' && !m && p.textContent.length < 59 && !/^Thinking/.test(p.textContent);
  if (m) { const h = el('p', 'hd', m[1]); p.textContent = p.textContent.slice(m[0].length); node.prepend(h); } else if (all) p.className = 'hd';
}
