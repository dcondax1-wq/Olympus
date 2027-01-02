// WHAT THE AI SENDS, READ WHILE IT ARRIVES (STUDIOAI, 2027-01-02). The writer answers in plain html with a comment in front of each part, never html packed in JSON (that wastes room and gets cut):
//   <style>...</style>  <!--@section hero | Opening--> <section ...>...</section>  ...  <!--@end-->          more marks when something is changed: <!--@look {json}--> <!--@remove id--> <!--@after id--> <!--@title New name--> <!--@said one line-->
// createReader({ onCss, onStart, onSection, onMark }) -> { push(text), end({ cut }) -> { css, sections, marks, ended, whole } }          a part counts as finished when the next mark is there (or the answer really ended)
// A model that forgot the marks and sent one whole document is read too (fromDocument). Plain ES2020, no DOM. Test: node tests/test_studio_ai.mjs

const MARK = /<!--\s*@?\s*(section|end|look|remove|after|title|said|css)\b\s*([^]*?)-->/i;
export const idOf = (s) => String(s || '').toLowerCase().replace(/['’]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 32);
const label = (s) => String(s || '').replace(/[<>]/g, '').replace(/\s+/g, ' ').trim().slice(0, 48);
const unfence = (s) => s.replace(/^\s*```[a-z]*\s*\n?/i, '').replace(/\n?\s*```\s*$/, '');

export function createReader(on = {}) {
  let buf = '', cur = null, css = '', ended = false, all = ''; const sections = [], marks = [];
  const takeCss = (html) => html.replace(/<style\b[^>]*>([\s\S]*?)<\/style\s*>/gi, (_, c) => { css += (css ? '\n' : '') + c.trim(); if (on.onCss) on.onCss(css, c.trim()); return ''; });
  function finish(text, sure) {
    const html = takeCss(text); if (!cur) return; const s = { id: cur.id, label: cur.label, html: html.trim(), cut: !sure }; if (cur.after) s.after = cur.after; cur = null;
    if (!s.html) return; const i = sections.findIndex((x) => x.id === s.id); if (i >= 0) { if (s.cut) return; sections[i] = s; } else sections.push(s); if (sure && on.onSection) on.onSection(s, sections.length);
  }
  let after = '';
  function mark(kind, rest) {
    kind = kind.toLowerCase(); rest = rest.trim();
    if (kind === 'section') { const [a, ...b] = rest.split('|'), id = idOf(a) || `part-${sections.length + 1}`; cur = { id, label: label(b.join('|')) || label(a.replace(/[-_]+/g, ' ')).replace(/^./, (c) => c.toUpperCase()), after }; after = ''; if (on.onStart) on.onStart(cur.id, cur.label); return; }
    if (kind === 'end') { ended = true; return; } if (kind === 'css') return; if (kind === 'after') { after = idOf(rest); return; }
    const m = { kind, text: rest }; marks.push(m); if (on.onMark) on.onMark(m);
  }
  function eat(last) {
    for (let m; !ended && (m = MARK.exec(buf));) { const before = buf.slice(0, m.index); buf = buf.slice(m.index + m[0].length); const k = m[1].toLowerCase(); if (cur && !before.trim() && k !== 'section' && k !== 'end') { if (k === 'after') cur.after = idOf(m[2].trim()); else mark(k, m[2]); continue; } finish(before, true); mark(k, m[2]); }          // a small mark between the part's own mark and its html belongs to that part
    // the stylesheet is given on as soon as it is closed, so the first part is never shown naked
    if (!cur && !last) { const k = buf.toLowerCase().indexOf('</style>'); if (k >= 0) { takeCss(buf.slice(0, k + 8)); buf = buf.slice(k + 8); } }
  }
  return {
    push(t) { if (!t) return; all += t; buf += t; eat(false); },
    /** cut = the answer stopped in the middle: the part that was being written is marked, never shown as finished */
    end({ cut = false } = {}) {
      if (!ended) { buf = buf.replace(/\n?\s*```\s*$/, ''); eat(true); const whole = !cut && balanced(buf); if (cur) finish(buf, whole); else takeCss(buf); }
      let list = sections; if (!list.length && all.length > 200) { const d = fromDocument(unfence(all.replace(/^[\s\S]*?(?=<(?:!doctype|html|head|style|body|header|section|main|div|nav))/i, '')), cut); if (d.sections.length) { list = d.sections; css = css || d.css; for (const s of list) if (!s.cut && on.onSection) on.onSection(s, list.indexOf(s) + 1); } }
      return { css, sections: list.filter((s) => !s.cut), half: list.filter((s) => s.cut), marks, ended: ended || (!cut && !!list.length && !list.some((s) => s.cut)), size: all.length };
    },
    get now() { return cur ? cur.label : ''; }, get size() { return all.length; },
  };
}
/** does the text close every big tag it opens? (a cheap look, for "was the last part whole") */
export function balanced(html) { const n = (rx) => (String(html).match(rx) || []).length; return !/<[^>]*$/.test(html) && ['section', 'div', 'footer', 'nav', 'script', 'ul', 'form', 'header', 'table'].every((t) => n(new RegExp(`<${t}\\b`, 'gi')) <= n(new RegExp(`</${t}\\s*>`, 'gi'))); }

/** a whole document without marks -> the same shape: the children of body (or of main) are the parts */
export function fromDocument(doc, cut = false) {
  let css = ''; const s = String(doc).replace(/<style\b[^>]*>([\s\S]*?)<\/style\s*>/gi, (_, c) => { css += `${c}\n`; return ''; }).replace(/<head\b[\s\S]*?<\/head\s*>/i, '').replace(/<!doctype[^>]*>|<\/?(?:html|head|body|main)\b[^>]*>|<title>[\s\S]*?<\/title>|<(?:meta|link)\b[^>]*>/gi, ''), out = [], used = new Set(); let rest = s, scripts = '';
  const top = tops(rest); for (const t of top) {
    if (t.name === 'script') { scripts += t.html; continue; } if (!/^(?:section|header|footer|nav|div|article|aside|form|main)$/.test(t.name)) { if (out.length) out[out.length - 1].html += t.html; continue; }
    const head = /<h[12]\b[^>]*>([\s\S]*?)<\/h[12]>/i.exec(t.html), own = /\bid\s*=\s*["']?([\w-]+)/i.exec(t.html.slice(0, t.html.indexOf('>') + 1)), name = own ? own[1].replace(/[-_]+/g, ' ') : t.name === 'nav' || t.name === 'header' ? 'menu' : t.name === 'footer' ? 'foot' : head ? head[1].replace(/<[^>]+>/g, '') : `part ${out.length + 1}`; let id = idOf(own ? own[1] : name.split(' ').slice(0, 3).join(' ')) || `part-${out.length + 1}`; while (used.has(id)) id += '-2'; used.add(id);
    out.push({ id, label: label(name).replace(/^./, (c) => c.toUpperCase()), html: t.html, cut: !t.closed });
  }
  if (scripts && out.length) out[out.length - 1].html += scripts; if (cut && out.length) out[out.length - 1].cut = out[out.length - 1].cut || !balanced(out[out.length - 1].html);
  return { css: css.trim(), sections: out };
}
const VOID = /^(?:area|base|br|col|embed|hr|img|input|link|meta|param|source|track|wbr)$/i;
/** the outermost elements of a piece of html, in order */
export function tops(html) {
  const out = [], rx = /<!--[\s\S]*?-->|<(script|style)\b[^>]*>[\s\S]*?<\/\1\s*>|<(\/?)([a-zA-Z][\w:-]*)((?:"[^"]*"|'[^']*'|[^'">])*)>/gi; let deep = 0, from = 0, name = '';
  for (let m; (m = rx.exec(html));) {
    if (m[1]) { if (!deep) out.push({ name: m[1].toLowerCase(), html: m[0], closed: true }); continue; } if (!m[3] || VOID.test(m[3]) || /\/\s*$/.test(m[4] || '')) continue;
    if (m[2]) { if (!deep) continue; if (--deep === 0) out.push({ name, html: html.slice(from, m.index + m[0].length), closed: true }); } else { if (!deep) { from = m.index; name = m[3].toLowerCase(); } deep++; }
  }
  if (deep) out.push({ name, html: html.slice(from), closed: false }); return out;
}

/** the first whole JSON object in a text, whatever stands around it; a cut one is closed as well as it can be */
export function json(raw) {
  const s = String(raw == null ? '' : raw).replace(/<think>[\s\S]*?<\/think>/g, ''), i = s.indexOf('{'); if (i < 0) return null; let d = [], q = false, k = i, safe = -1, stack = [];
  for (; k < s.length; k++) { const c = s[k]; if (q) { if (c === '\\') k++; else if (c === '"') q = false; continue; } if (c === '"') q = true; else if (c === '{' || c === '[') d.push(c === '{' ? '}' : ']'); else if (c === '}' || c === ']') { d.pop(); if (!d.length) break; safe = k + 1; stack = d.slice(); } }
  const tries = d.length ? (safe > 0 ? [s.slice(i, safe) + stack.reverse().join('')] : []) : [s.slice(i, k + 1)]; for (const t of tries) for (const x of [t, t.replace(/,\s*([}\]])/g, '$1'), t.replace(/,\s*([}\]])/g, '$1').replace(/[\u0000-\u001f]+/g, ' ')]) try { const v = JSON.parse(x); if (v && typeof v === 'object') return v; } catch (e) { /* the next way */ } return null;
}
