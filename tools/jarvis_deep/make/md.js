/* A finished text (deep research, an answer he wants to keep) -> parts of a page, without a call (APPMAKE, 2027-01-02). Markdown in, clean HTML out: headings cut it into parts, tables scroll, links to https
 * pages stay as links. Pure. */
import { esc, slug } from './clean.js';
const inline = (x) => esc(x).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*|__([^_]+)__/g, (z, a, b) => `<b>${a || b}</b>`).replace(/(^|[\s(])\*([^*\n]+)\*/g, '$1<i>$2</i>').replace(/!?\[([^\]]{1,200})\]\((https:\/\/[^\s)]+)\)/g, '<a href="$2" rel="noopener noreferrer">$1</a>').replace(/!?\[([^\]]{1,200})\]\([^)]*\)/g, '$1');
export function parts(text, title) {
  const L = String(text || '').replace(/\r/g, '').split('\n'), out = [], seen = new Set(); let cur = null, i = 0; const open = (label, h) => { let id = slug(label || 'text'); while (seen.has(id)) id = `${id.slice(0, 28)}-${seen.size}`; seen.add(id); cur = { id, label: String(label || 'Text').slice(0, 70), html: h || '' }; out.push(cur); }, add = (h) => { if (!cur) open(title || 'Text', title ? `<h1>${inline(title)}</h1>` : ''); cur.html += h; };
  while (i < L.length) {
    const l = L[i], h = /^(#{1,6})\s+(.+?)\s*#*$/.exec(l); if (h) { const n = h[1].length, t = h[2].replace(/\*\*/g, ''); if (n <= 2 || !cur) { if (!out.length && title && n === 1) open(t, `<h1>${inline(t)}</h1>`); else { if (!out.length && title) add(''); open(t, `<h2>${inline(t)}</h2>`); } } else add(`<h3>${inline(t)}</h3>`); i++; continue; }
    if (!l.trim()) { i++; continue; } if (/^\s*(?:---+|\*\*\*+)\s*$/.test(l)) { i++; continue; }
    if (/^\s*```/.test(l)) { const c = []; i++; while (i < L.length && !/^\s*```/.test(L[i])) c.push(L[i++]); i++; add(`<div class="scroll"><pre><code>${esc(c.join('\n'))}</code></pre></div>`); continue; }
    if (/^\s*\|.*\|\s*$/.test(l) && /^\s*\|?[\s:|-]+\|?\s*$/.test(L[i + 1] || '') && /-/.test(L[i + 1] || '')) { const row = (x) => x.trim().replace(/^\||\|$/g, '').split('|').map((c) => inline(c.trim())), head = row(l); i += 2; const R = []; while (i < L.length && /^\s*\|/.test(L[i])) R.push(row(L[i++])); add(`<div class="scroll"><table><thead><tr>${head.map((c) => `<th>${c}</th>`).join('')}</tr></thead><tbody>${R.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`); continue; }
    const li = /^(\s*)(?:([-*+•])|(\d+)[.)])\s+(.+)$/.exec(l); if (li) { const tag = li[3] ? 'ol' : 'ul'; let h2 = ''; while (i < L.length) { const m = /^(\s*)(?:([-*+•])|(\d+)[.)])\s+(.+)$/.exec(L[i]); if (!m) { if (/^\s{2,}\S/.test(L[i]) && h2) { h2 = h2.replace(/<\/li>$/, ` ${inline(L[i].trim())}</li>`); i++; continue; } break; } if (!!m[3] !== (tag === 'ol') && !m[1]) break; h2 += `<li>${inline(m[4])}</li>`; i++; } add(`<${tag}>${h2}</${tag}>`); continue; }
    if (/^\s*>/.test(l)) { const q = []; while (i < L.length && /^\s*>/.test(L[i])) q.push(L[i++].replace(/^\s*>\s?/, '')); add(`<blockquote><p>${inline(q.join(' '))}</p></blockquote>`); continue; }
    const p = []; while (i < L.length && L[i].trim() && !/^(?:#{1,6}\s|\s*```|\s*\||\s*>|\s*(?:[-*+•]|\d+[.)])\s)/.test(L[i])) p.push(L[i++].trim()); if (!p.length) p.push(L[i++].trim()); add(`<p>${inline(p.join(' '))}</p>`);
  }
  return out.map((x) => ({ ...x, html: `<section id="${x.id}"><div class="wrap">${x.html}</div></section>` }));
}
