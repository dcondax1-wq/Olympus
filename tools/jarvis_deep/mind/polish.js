/* JARVIS in the Claude app: from what Claude writes to what he reads (2027-01-01). Pure.
 *   split(text)   -> { body, next, note, look, desk, show, keep, fixed }   the lines after the answer that only the page reads (character.js tail())
 *   clean(text)   -> house style: no filler at the front, no em dash, no shouting, no emoji; code and quotes stay as they are
 *   stream(whole) -> the part that may be shown while words are still coming ('' = not yet)
 *   spoken(text)  -> what the voice says */
const arr = (x) => (Array.isArray(x) ? x : []);
const cut = (s, n) => { s = String(s == null ? '' : s).trim(); return s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s; };
const TAIL = /(?:^|\n)[ \t>*`-]*@@ ?(next|note|look|desk|show|keep|fixed)\b:?/i;

export function split(text) {
  const s = String(text || ''), m = TAIL.exec(s), out = { body: m ? s.slice(0, m.index) : s, next: [], note: '', look: '', desk: false, show: null, keep: false, fixed: '' }; if (!m) return out;
  for (const l of s.slice(m.index).split('\n')) {
    const x = /^[ \t>*`-]*@@ ?(next|note|look|desk|show|keep|fixed)\b:?[ \t]*(.*?)[ \t`*]*$/i.exec(l); if (!x) continue; const k = x[1].toLowerCase(), v = x[2].trim();
    if (k === 'next') out.next = v.split(/\s*\|\s*/).map((t) => t.replace(/^["'\d.)\s-]+|["'\s]+$/g, '')).filter((t) => t.length > 3 && t.length < 110).slice(0, 2);
    else if (k === 'note') { if (v.length > 5 && !/^(?:none|nothing|no|n\/a|-)\W*$/i.test(v)) out.note = cut(v.replace(/^["']|["']$/g, ''), 240); }
    else if (k === 'look') out.look = cut(v.replace(/^["']|["']$/g, ''), 300);
    else if (k === 'desk') out.desk = true; else if (k === 'keep') out.keep = true; else if (k === 'fixed') out.fixed = cut(v, 130);
    else { try { out.show = picture(JSON.parse(v)); } catch (e) { /* no picture then */ } }
  }
  return out;
}
/** a picture a model drew from its own answer: only the kinds draw() knows, only numbers */
export function picture(j) {
  if (!j || typeof j !== 'object') return null; const kind = String(j.kind || ''), title = cut(j.title, 90), unit = ['$', '%'].includes(j.unit) ? j.unit : '', num = (v) => (typeof v === 'number' ? v : parseFloat(String(v).replace(/[$,%\s]/g, '')));
  const P = (L, n) => arr(L).map((x) => (Array.isArray(x) ? [cut(x[0], 40), num(x[1])] : x && typeof x === 'object' ? [cut(x.name || x.label || x.t, 40), num(x.value != null ? x.value : x.v)] : [])).filter((x) => x[0] && Number.isFinite(x[1])).slice(0, n);
  if (!title) return null;
  if (kind === 'steps') { const I = arr(j.items).map((x) => cut(typeof x === 'string' ? x : x && (x.t || x.name || arr(x)[0]), 140)).filter(Boolean).slice(0, 8); return I.length > 1 ? { kind, title, unit: '', data: { items: I.map((t) => ({ t, done: false })) }, from: '' } : null; }
  if (kind === 'line') { const I = P(j.points || j.items, 90); return I.length > 2 ? { kind, title, unit, data: { points: I }, from: '' } : null; }
  const I = P(j.items || j.parts, 8); if (I.length < 2) return null;
  if (kind === 'split') return I.some((x) => x[1] < 0) ? null : { kind, title, unit, data: { parts: I }, from: '' };
  if (kind === 'compare') return { kind, title, unit, data: { items: I.map(([name, value]) => ({ name, value, max: Math.max(...I.map((z) => Math.abs(z[1]))) })) }, from: '' };
  return kind === 'bars' ? { kind, title, unit, data: { items: I }, from: '' } : null;
}

/* what nobody wants to read first, or last */
const FILL = /^\s*(?:(?:great|good|excellent|interesting|fantastic|fair|love(?:ly)?|nice) (?:question|one|choice|point|pick)(?:,? (?:sir|there))?|(?:certainly|absolutely|of course|sure(?: thing)?|definitely|indeed|happy to help|no problem|gladly|got it|understood|alright|okay so|ok so)(?:,? sir)?|i(?:'d| would) be (?:happy|glad) to(?: help)?[^.!\n]{0,60}|(?:here(?:'s| is| are)|this is) (?:a |an |the |your |my |some |what )?(?:quick |short |brief |simple )?(?:answer|overview|summary|breakdown|rundown|look|explanation|what i found)[^.:!\n]{0,60}|let me (?:think|explain|break (?:it|this) down|look|check|see|pull)[^.:!\n]{0,60}|as an ai[^,.]{0,60},?)\s*(?:[.!:,]+|\n|$)\s*/i;
const LAST = /(?:^|\s)(?:(?:please )?(?:let me know|feel free to|don't hesitate to|just (?:ask|say the word))[^.!?\n]{0,140}[.!?]|i hope (?:this|that) helps[^.!?\n]{0,60}[.!?]|(?:would you like|do you want|want) me to [^.!?\n]{0,140}\?|is there anything else[^.!?\n]{0,80}\?)\s*$/i;
const EMO = /(?:[\u{1F000}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{2B50}\u{2B55}\u{1F1E6}-\u{1F1FF}]\u{FE0F}?\u{200D}?)+ ?/gu;
/** his words untouched: code blocks and `code`; everything else by f */
const outside = (t, f) => t.split(/(```[\s\S]*?(?:```|$)|`[^`\n]+`)/).map((x, i) => (i % 2 ? x : f(x))).join('');
function style(t) {
  return outside(t, (x) => x.replace(EMO, '').replace(/(\d)\s*[—–]\s*(?=\d)/g, '$1-').replace(/^(\s*)[—–]\s+/gm, '$1- ').replace(/\s*—\s*/g, ', ').replace(/ – /g, ', ').replace(/,\s*,/g, ',').replace(/, ([.;:?])/g, '$1')
    .replace(/([a-z"')\]*])!+(?=\s|$|["')*])/gi, '$1.').replace(/\?!+|!+\?/g, '?'));
}
const big = (t) => t.replace(/^(\s*(?:\*\*)?)([a-z])(?=[a-z' ])/, (_, a, b) => a + b.toUpperCase());
export function clean(text) {
  let t = String(text || '').replace(/\r/g, '').trim(), m;
  for (let i = 0; i < 2; i++) { const u = t.replace(FILL, ''); if (u === t || !u.trim()) break; t = big(u.trim()); }
  t = style(t); while ((m = LAST.exec(t)) && m.index > 40) t = t.slice(0, m.index).trim();
  return t.replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
}
/** while words arrive: nothing of the last lines, no half filler, no half mark; the whole so far, in house style */
export function stream(whole, done) {
  let t = String(whole || ''); const m = TAIL.exec(t); if (m) t = t.slice(0, m.index); else t = t.replace(/\n[ \t>*`-]*@{0,2}[a-z]{0,4}$/i, (x) => (/@/.test(x) ? '' : x));
  if (!m && /^\s*@/.test(t)) return ''; if (!done && !m) { const head = t.trimStart(); if (head.length < 24 && !/[.?:\n]/.test(head)) return ''; if (head.length < 110 && FILL.test(head + '.') && !/[.!:\n]\s+\S/.test(head)) return ''; if (/^(?:let me|i'll|i will|checking|looking|pulling|one (?:moment|second)|give me)\b/i.test(head) && head.length < 90) return ''; }
  return clean(t).replace(/\*\*([^*\n]{0,60})$/, (x, a) => (/\*\*$/.test(x) ? x : a));
}

/* ------------------------------------------------------------------ for the ear */
const ENDS = /[.!?]["')\]]?$/;
export function sayable(t) {
  return String(t || '').replace(/```[\s\S]*?(?:```|$)/g, ' ').replace(/^\s*\|.*\|\s*$/gm, '').replace(/^#{1,6}\s+/gm, '').replace(/\*\*|__|`/g, '').replace(/^\s*(?:[-*•]|\d+[.)])\s+/gm, '').replace(/https?:\/\/\S+/g, '')
    .replace(/(\d)\s?%/g, '$1 percent').replace(/~\s?(?=[$\d])/g, 'about ').replace(/\s*->\s*/g, ' to ').replace(/[ \t]+/g, ' ').split('\n').map((l) => l.trim()).filter(Boolean).map((l) => (ENDS.test(l) ? l : l.replace(/[:;,]$/, '') + '.')).join(' ');
}
/** short answers whole; a long one by its heart: the first sentences up to about 320 letters, and where the rest is */
export function spoken(text, REST) {
  text = String(text || '').replace(/ ?\[\d{1,2}\](?=[\s.,;:)]|$)/gm, ''); const s = sayable(text); if (s.length < 460) return s; const L = s.match(/[^.!?]+(?:[.!?](?!\s|$)[^.!?]*)*[.!?]+["')]*\s*/g) || [s]; let t = '';
  for (const x of L) { if (t && t.length + x.length > 340) break; t += x; } t = t.trim() || cut(s, 320); return /```|^\s*\|/m.test(String(text)) || s.length > t.length + 200 ? `${t} ${REST || 'The rest is on your screen.'}` : t;
}
/** the first sentence, for "do not open like this again" */
export const opening = (text) => cut((/^(?:[^.!?\n]|[.](?=\d))+[.!?]?/.exec(sayable(text)) || [''])[0], 110);
