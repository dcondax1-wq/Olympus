// THE ANSWER'S OWN WRITING (owner 2027-01-01: "the highest quality possible"): markdown in, a plain tree out. Pure, no page: runs in node too.
//   parse(md, { open }) -> [block]     open = more is coming: half a mark, half a row of a table, half a link is held back or read as it will be, so nothing ever flickers on the screen
//   block  { t: 'p', c } · { t: 'h', l, c } · { t: 'ul' | 'ol', start, items: [{ c: [block], tick }] } · { t: 'table', al, head, rows } · { t: 'code', lang, text, open } · { t: 'quote', c } · { t: 'math', tex, open } · { t: 'hr' }
//   inline string · { t: 'b' | 'i' | 's' | 'a', c, href } · { t: 'code' | 'math', x } · { t: 'cite', n } · { t: 'br' } · { t: 'img', src, alt }
//   shaped(md) -> does it carry any shape at all      plainOf(md) -> the same words without the marks (the log, the voice)
//   nextOf(md, open) -> { md, next: [question] }      copyOf(md) -> what Copy takes along      okLink(href), okPic(src) -> the address, or '' : a link opens nothing that runs; a picture comes only from our own site, the answer itself, or Wikimedia (an address can carry his words away)
// Money is never maths: "$5 and $10" stays money, "$x^2$" is maths.      Test: tests/test_p0101_screen_parse.mjs
const SELF = (() => { try { return new URL('../../', import.meta.url).origin; } catch (_) { return ''; } })();
export function okLink(h) { try { const s = String(h || '').trim(); if (/^(?:mailto|tel|sms):[^\s<>]+$/i.test(s)) return s; const u = new URL(s); return u.protocol === 'https:' && !u.username ? u.href : ''; } catch (_) { return ''; } }
export function okPic(h) { const s = String(h || '').trim(); if (/^data:image\/(?:png|jpeg|webp|gif);base64,[A-Za-z0-9+/=]+$/i.test(s) || /^blob:/.test(s)) return s; try { const u = new URL(s, SELF && SELF !== 'null' ? SELF + '/' : 'https://self.invalid/'); if (u.username) return ''; if (SELF && SELF !== 'null' && u.origin === SELF) return u.href; return u.protocol === 'https:' && u.hostname === 'upload.wikimedia.org' ? u.origin + u.pathname : ''; } catch (_) { return ''; } }

const FENCE = /^(\s*)(`{3,}|~{3,})\s*([\w+#.-]*)[^`]*$/, HEAD = /^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$/, ITEM = /^(\s*)([-*+\u2022]|\d{1,3}[.)])\s+(.*)$/, RULE = /^\s{0,3}(?:(?:-\s*){3,}|(?:\*\s*){3,}|(?:_\s*){3,})$/, DELIM = /^\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?\s*$/, QUOTE = /^\s{0,3}>\s?(.*)$/, BOLDROW = /^\s*(?:\*\*|__)([^*_]{2,80}?)(?:\*\*|__):?\s*$/;
const isTable = (a, b) => /\|/.test(a || '') && /\|/.test(b || '') && /-/.test(b) && DELIM.test(b);

/** one row of a table, a \| inside a cell and a | inside `code` stay */
export function cells(row) {
  const s = row.trim().replace(/^\|/, ''), out = []; let w = '', code = false;
  for (let i = 0; i < s.length; i++) { const c = s[i]; if (c === '\\' && s[i + 1] === '|') { w += '|'; i++; continue; } if (c === '`') code = !code; if (c === '|' && !code) { out.push(w.trim()); w = ''; } else w += c; }
  if (w.trim() || !/\|\s*$/.test(s)) out.push(w.trim()); return out;
}

/* ------------------------------------------------------------------ inside a line */
const esc = /^\\([\\`*_{}[\]()#+\-.!|$~>])/;
/** the end of a $...$ that is maths, or -1: never money */
function dollar(s, i) {
  if (/\s/.test(s[i + 1] || ' ')) return -1; let j = i + 1; for (; j < s.length; j++) { if (s[j] === '\n') return -1; if (s[j] === '\\') { j++; continue; } if (s[j] === '$') break; }
  if (j >= s.length || j === i + 1 || j - i > 240 || /\s/.test(s[j - 1]) || /[\dA-Za-z]/.test(s[j + 1] || '')) return -1;
  const x = s.slice(i + 1, j); if (/^[\d.,]+\s*(?:[kmb]n?|%|million|billion)?$/i.test(x)) return -1; if (/[\\^_]/.test(x) || /^[A-Za-z]'?$/.test(x) || /^-?\d*[A-Za-z]$/.test(x)) return j;
  return /[=+*/<>-]/.test(x) && !/[A-Za-z]{4,}/.test(x) && /[A-Za-z]/.test(x) && !/^\d[\d.,]*[\s/-]/.test(x) ? j : -1;
}
const word = (c) => !!c && /[\p{L}\p{N}]/u.test(c);
/** the place where a mark closes, or -1 */
function shut(s, i, m) {
  for (let j = i; j < s.length; j++) {
    if (s[j] === '\\') { j++; continue; } if (s[j] === '`') { const k = s.indexOf('`', j + 1); if (k > 0) { j = k; continue; } }
    if (s.startsWith(m, j) && !/\s/.test(s[j - 1] || ' ') && j > i) { if (m.length === 1 && s[j + 1] === m) { j++; continue; } if (m[0] === '_' && word(s[j + m.length])) continue; if (m === '**' && s[j + 2] === '*') return j + 1; return j; }
  } return -1;
}
export function inline(s, open, deep = 0) {
  const out = []; let w = ''; const put = (x) => { if (w) { out.push(w); w = ''; } if (x) out.push(x); }, sub = (t, o) => (deep > 5 ? [t] : inline(t, o, deep + 1));
  for (let i = 0; i < s.length;) {
    const c = s[i], rest = s.slice(i, i + 3); let m;
    if (c === '\n') { put({ t: 'br' }); i++; continue; }
    if (c === '\\') {
      if (s[i + 1] === '(' || s[i + 1] === '[') { const e = s.indexOf(s[i + 1] === '(' ? '\\)' : '\\]', i + 2); if (e > 0) { put({ t: 'math', x: s.slice(i + 2, e).trim() }); i = e + 2; continue; } if (open) { put(); return out; } }
      m = esc.exec(s.slice(i, i + 2)); if (m) { w += m[1]; i += 2; continue; } if (open && i === s.length - 1) break;
    }
    if (c === '`') { const n = /^`+/.exec(s.slice(i))[0], e = s.indexOf(n, i + n.length); if (e > 0) { put({ t: 'code', x: s.slice(i + n.length, e).replace(/^ (.*) $/, '$1') }); i = e + n.length; continue; } if (open) { const x = s.slice(i + n.length); if (x) put({ t: 'code', x }); put(); return out; } }
    if (c === '$') { const e = dollar(s, i); if (e > 0) { put({ t: 'math', x: s.slice(i + 1, e) }); i = e + 1; continue; } if (open && s.indexOf('$', i + 1) < 0 && /^\$[A-Za-z\\][^\s$]{0,40}$/.test(s.slice(i))) { put(); return out; } }
    if (c === '!' && s[i + 1] === '[') { m = /^!\[([^\]\n]*)\]\(\s*<?([^)\s>]+)>?(?:\s+"[^"]*")?\s*\)/.exec(s.slice(i)); if (m) { put(okPic(m[2]) ? { t: 'img', src: okPic(m[2]), alt: m[1] } : null); i += m[0].length; continue; } if (open && !/\n/.test(s.slice(i))) { put(); return out; } }
    if (c === '[') {
      m = /^\[(\d{1,2}(?:\s*,\s*\d{1,2})*)\](?!\()/.exec(s.slice(i)); if (m && !(open && i + m[0].length === s.length)) { m[1].split(',').forEach((n) => put({ t: 'cite', n: +n })); i += m[0].length; continue; }
      m = /^\[((?:[^[\]\n]|\[[^\]\n]*\])*)\]\(\s*<?([^()\s>]*(?:\([^()\s]*\)[^()\s>]*)*)>?(?:\s+"[^"]*")?\s*\)/.exec(s.slice(i)); if (m) { const h = okLink(m[2]), t = sub(m[1]); if (h) put({ t: 'a', c: t, href: h }); else { put(); out.push(...t); } i += m[0].length; continue; }
      if (open) { m = /^\[([^\]\n]*)(?:\](?:\([^)\s]*)?)?$/.exec(s.slice(i)); if (m) { const t = m[1].replace(/^\d{1,2}$/, ''); put(); if (t && /\]\(/.test(s.slice(i))) out.push(...sub(t, true)); return out; } }
    }
    if (c === '\u3010') { m = /^\u3010(\d{1,2})[^\u3011]{0,40}\u3011/.exec(s.slice(i)); if (m) { put({ t: 'cite', n: +m[1] }); i += m[0].length; continue; } }
    if (c === '<') { m = /^<(https:\/\/[^\s<>]+)>/.exec(s.slice(i)); if (m && okLink(m[1])) { put({ t: 'a', c: [nice(m[1])], href: okLink(m[1]) }); i += m[0].length; continue; } m = /^<br\s*\/?>/i.exec(s.slice(i)); if (m) { put({ t: 'br' }); i += m[0].length; continue; } }
    if (c === 'h' && !word(s[i - 1]) && /^https:\/\//.test(s.slice(i, i + 8))) { m = /^https:\/\/[^\s<>"'`]+/.exec(s.slice(i)); const u = m[0].replace(/[.,;:!?)\]*_]+$/, (x) => (x[0] === ')' && m[0].includes('(') ? ')' : '')); if (open && i + m[0].length === s.length) { put(); return out; } if (okLink(u)) { put({ t: 'a', c: [nice(u)], href: okLink(u) }); i += u.length; continue; } }
    const mk = rest.startsWith('**') ? '**' : rest.startsWith('__') ? '__' : rest.startsWith('~~') ? '~~' : c === '*' || c === '_' ? c : '';
    if (mk) {
      const nx = s[i + mk.length], can = nx && !/\s/.test(nx) && !(mk[0] === '_' && word(s[i - 1])) && !(mk === '*' && /\d/.test(s[i - 1] || '') && /[\d(]/.test(nx));
      if (can) { const e = shut(s, i + mk.length, mk); if (e > 0) { put({ t: mk === '~~' ? 's' : mk.length === 2 ? 'b' : 'i', c: sub(s.slice(i + mk.length, e)) }); i = e + mk.length; continue; } if (open) { const c2 = sub(s.slice(i + mk.length).replace(/[*_~]+$/, ''), true); put(c2.length ? { t: mk === '~~' ? 's' : mk.length === 2 ? 'b' : 'i', c: c2 } : null); return out; } }
      else if (open && !nx) break; w += mk; i += mk.length; continue;
    }
    w += c; i++;
  }
  put(); return out;
}
const nice = (u) => { try { const x = new URL(u); return x.hostname.replace(/^www\./, '') + (x.pathname.length > 1 ? x.pathname.replace(/\/$/, '').slice(0, 30) + (x.pathname.length > 31 ? '\u2026' : '') : ''); } catch (_) { return u; } };

/* ------------------------------------------------------------------ the blocks */
const starts = (L, i) => FENCE.test(L[i]) || HEAD.test(L[i]) || ITEM.test(L[i]) || RULE.test(L[i]) || QUOTE.test(L[i]) || /^\s*(?:\$\$|\\\[)/.test(L[i]) || isTable(L[i], L[i + 1]);
function blocks(L, open, deep) {
  const out = [], n = L.length; let i = 0; const add = (b, from, to) => { b.src = L.slice(from, to).join('\n'); out.push(b); };
  while (i < n) {
    const line = L[i], last = (k) => open && k >= n; let m; if (!line.trim()) { i++; continue; }
    if ((m = FENCE.exec(line))) {
      const from = i, pad = m[1].length, end = new RegExp('^\\s*' + (m[2][0] === '`' ? '`' : '~') + '{' + m[2].length + ',}\\s*$'), B = []; i++; while (i < n && !end.test(L[i])) B.push(L[i++].replace(new RegExp('^\\s{0,' + pad + '}'), '')); const done = i < n; if (done) i++;
      if (!done && open && B.length && /^\s*`{1,2}$/.test(B[B.length - 1])) B.pop(); add({ t: 'code', lang: m[3].toLowerCase(), text: B.join('\n').replace(/\s+$/, ''), open: !done && !!open }, from, i); continue;
    }
    if (/^\s*(?:\$\$|\\\[)/.test(line)) {
      const from = i, end = /^\s*\$\$/.test(line) ? '$$' : '\\]'; let x = line.replace(/^\s*(?:\$\$|\\\[)/, ''), at = x.indexOf(end); while (at < 0 && ++i < n) { x += '\n' + L[i]; at = x.indexOf(end); }
      i++; if (at >= 0 && !x.slice(at + 2).trim().replace(/^[.,;]$/, '')) { add({ t: 'math', tex: x.slice(0, at).trim() }, from, i); continue; } if (at < 0 && open) { add({ t: 'math', tex: '', open: true }, from, n); return out; }
      add({ t: 'p', c: inline(L.slice(from, i).join('\n').replace(/\$\$([^$]+)\$\$/g, (_, t) => `\\(${t}\\)`)) }, from, i); continue;
    }
    if ((m = HEAD.exec(line))) { i++; if (m[2]) add({ t: 'h', l: Math.min(4, Math.max(2, m[1].length)), c: inline(m[2].replace(/^\*\*(.*)\*\*$/, '$1'), last(i)) }, i - 1, i); continue; }
    if (RULE.test(line)) { i++; if (!last(i)) add({ t: 'hr' }, i - 1, i); continue; }
    if (isTable(line, L[i + 1])) {
      if (last(i + 2)) break; const from = i, head = cells(line), al = cells(L[i + 1]).map((c) => (/^:-+:$/.test(c) ? 'c' : /-:$/.test(c) ? 'r' : '')), rows = []; i += 2;
      while (i < n && /\|/.test(L[i]) && L[i].trim()) { if (last(i + 1)) { i = n; break; } rows.push(cells(L[i++])); }          // the row that is still being written waits
      const W = head.length, fit = (r) => { const x = r.slice(0, W); while (x.length < W) x.push(''); return x.map((c) => inline(c)); };
      add({ t: 'table', al, head: fit(head), rows: rows.map(fit), raw: rows, hraw: head, open: last(i) }, from, i); continue;
    }
    if (open && i === n - 1 && /^\s*\|/.test(line)) break; if (open && i >= n - 2 && /^\s*\|.*\|\s*$/.test(line) && /^[\s|:-]*$/.test(L[i + 1] || '')) break;          // the head of a table before its line of dashes
    if (QUOTE.test(line)) { const from = i, B = []; while (i < n && L[i].trim() && (QUOTE.test(L[i]) || !starts(L, i))) { B.push(QUOTE.test(L[i]) ? QUOTE.exec(L[i])[1] : L[i]); i++; } const y = /^\s*\[!(\w+)\]\s*/.exec(B[0]), k = y ? y[1].toLowerCase() : ''; if (y) { B[0] = B[0].slice(y[0].length).trim(); if (B[0] && B[1] && B[1].trim() && !/[*`]/.test(B[0])) B[0] = `**${B[0]}**  `; } const c = deep > 4 ? [] : blocks(B, last(i), deep + 1); add({ t: 'quote', c, k }, from, i); continue; }
    if ((m = ITEM.exec(line)) && !(/^\d/.test(m[2]) && parseInt(m[2], 10) > 1 && !L.slice(i + 1).some((x) => /^\s*\d{1,3}[.)]\s/.test(x)))) {
      const from = i, pad = m[1].length, num = /\d/.test(m[2]), items = [], start = num ? parseInt(m[2], 10) : 0; let loose = false;
      while (i < n) {
        const k = ITEM.exec(L[i]); if (!k || k[1].length > pad + 1 || k[1].length < pad - 1 || /\d/.test(k[2]) !== num || RULE.test(L[i])) break; const body = [k[3]], inn = k[1].length + k[2].length + 1; i++; let gap = 0;
        while (i < n) { if (!L[i].trim()) { gap++; i++; continue; } const ind = /^\s*/.exec(L[i])[0].length; if (ind >= Math.min(inn, pad + 2) || (!gap && !starts(L, i))) { while (gap) { body.push(''); gap--; } body.push(L[i].slice(Math.min(ind, inn))); i++; } else break; }
        if (gap) { const nx = i < n && ITEM.exec(L[i]); if (nx && nx[1].length <= pad + 1 && /\d/.test(nx[2]) === num) loose = true; else i -= gap; }
        const tk = /^\[([ xX])\]\s+/.exec(body[0]); if (tk) body[0] = body[0].slice(tk[0].length); items.push({ tick: tk ? (tk[1] === ' ' ? 0 : 1) : null, c: deep > 5 ? [{ t: 'p', c: [body.join(' ')] }] : blocks(body, last(i), deep + 1) }); if (gap && !loose) break;
      }
      add({ t: num ? 'ol' : 'ul', start, items }, from, i); continue;
    }
    if (open && i === n - 1 && /^\s*(?:#{1,6}|[-*+\u2022]|\d{1,3}[.)]?|`{1,3}\w*|~{1,3}|-{2,}|>|\$|\\|\*{1,2})\s*$/.test(line)) break;          // only the start of a mark: wait for the rest
    const from = i, P = [line.trim()]; i++; while (i < n && L[i].trim() && !starts(L, i)) P.push(L[i++].trim()); const b = BOLDROW.exec(P[0]);
    if (b && P.length === 1 && !last(i) && !/[.!?]$/.test(b[1])) { add({ t: 'h', l: 3, c: inline(b[1].replace(/:$/, '')) }, from, i); continue; }
    if (last(i) && P.length > 1 && /^(?:#{1,6}|[-*+\u2022]|\d{1,3}[.)]?|`{1,3}\w*|\|.*)$/.test(P[P.length - 1])) P.pop();
    add({ t: 'p', c: inline(P.join('\n'), last(i)) }, from, i);
  }
  return out;
}
export function parse(md, o) { const open = !!(o && o.open), s = String(md == null ? '' : md).replace(/\r\n?/g, '\n').replace(/\t/g, '    ').replace(/<think>[\s\S]*?(?:<\/think>|$)/gi, '').slice(0, 60000); return blocks(s.split('\n'), open, 0); }

/** does it carry any shape of its own (then it is drawn as a whole answer), or is it just a few plain words */
export function shaped(md) {
  const s = String(md || ''); return /^\s*(?:`{3,}|~{3,})/m.test(s) || /^\s{0,3}#{1,6}\s+\S/m.test(s) || /^\s*\|.*\|/m.test(s) && /^\s*\|?\s*:?-{2,}/m.test(s) || (s.match(/^\s*(?:[-*+\u2022]|\d{1,3}[.)])\s+\S/gm) || []).length > 1 || /^\s*(?:\$\$|\\\[)/m.test(s) || /!\[[^\]]*\]\(/.test(s) || /^\s{0,3}>\s?\S/m.test(s);
}
const flat = (c) => c.map((x) => (typeof x === 'string' ? x : x.t === 'br' ? '\n' : x.t === 'cite' || x.t === 'img' ? '' : x.c ? flat(x.c) : x.x || '')).join('');
const said = (B) => B.map((b) => (b.t === 'p' || b.t === 'h' ? flat(b.c) : b.t === 'ul' || b.t === 'ol' ? b.items.map((x, i) => `${b.t === 'ol' ? `${b.start + i}. ` : '\u2022 '}${said(x.c)}`).join('\n') : b.t === 'table' ? [b.head].concat(b.rows).map((r) => r.map(flat).join(', ')).join('\n') : b.t === 'quote' ? said(b.c) : b.t === 'code' ? b.text : b.t === 'math' ? b.tex : '')).filter(Boolean).join('\n\n');
export const plainOf = (md) => said(parse(md)).replace(/[ \u00a0]{2,}/g, ' ').trim();
/** what Copy takes along: dashes and numbers for lists, a table with tabs (it lands in cells of a sheet), the code exactly as it is */
const line = (c) => flat(c).replace(/[ \u00a0]{2,}/g, ' ').replace(/ +([.,;:!?])/g, '$1').trim(), took = (B, tight) => B.map((b) => (b.t === 'p' || b.t === 'h' ? line(b.c) : b.t === 'ul' || b.t === 'ol' ? b.items.map((x, i) => `${b.t === 'ol' ? `${b.start + i}. ` : '- '}${took(x.c, true).replace(/\n/g, '\n   ')}`).join('\n') : b.t === 'table' ? [b.head].concat(b.rows).map((r) => r.map(line).join('\t')).join('\n') : b.t === 'quote' ? took(b.c) : b.t === 'code' ? b.text : b.t === 'math' ? b.tex : '')).filter(Boolean).join(tight ? '\n' : '\n\n');
export const copyOf = (md) => took(parse(md)).trim();
/** the last fence ```next holds the two questions he may ask now, one per line: they are buttons, never words of the answer. open = it is still coming (half a fence waits too) */
export function nextOf(md, open) { const s = String(md || ''), m = (open ? /(?:^|\n)\s*```(?:n(?:e(?:x(?:t(?:\n[\s\S]*)?)?)?)?)?$/ : /(?:^|\n)\s*```next[ \t]*\n([\s\S]*?)(?:\n\s*```\s*)?$/).exec(s) || (open ? /(?:^|\n)\s*```next[ \t]*\n[\s\S]*$/.exec(s) : null); return m ? { md: s.slice(0, m.index).trimEnd(), next: open ? [] : String(m[1] || '').split('\n').map((x) => x.replace(/^\s*(?:[-*\u2022]|\d[.)])\s*/, '').replace(/[*_`]/g, '').trim()).filter((x) => x.length > 3 && x.length < 90).slice(0, 2) } : { md: s, next: [] }; }
export const textOf = flat;
