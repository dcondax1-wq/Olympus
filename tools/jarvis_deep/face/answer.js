/* THE ANSWER inside the October screen (2027-01-01). One view: words stream in, a strong first line, then headings, lists, steps, tables, code, maths, quotes,
 * pictures, a visual with numbers, sources, next questions. No imports; look: answer.css; test: tests/test_p0101_appface_answer.cjs; the Reply shape: ../SEAM.md.
 * Everything from outside is text (textContent, never markup). A render touches only the blocks that changed: text -> blocks (kept by their source) -> small inline
 * nodes that grow at the end, so a finished line keeps its DOM nodes and its place. Words fade in as spans and are folded into plain text after half a second. */
const ALIVE = 40, FADE = 460, SMALL = 90;
const el = (t, c, s) => { const e = document.createElement(t); if (c) e.className = c; if (s != null) e.textContent = s; return e; };
const svg = (t, a, ...k) => { const e = document.createElementNS('http://www.w3.org/2000/svg', t); for (const n in a) e.setAttribute(n, a[n]); e.append(...k); return e; };
const arr = (x) => (Array.isArray(x) ? x : []), num = (x) => typeof x === 'number' && isFinite(x), str = (x) => (x == null ? '' : String(x));
const now = () => performance.now();
const fmt = (v, u) => { const a = Math.abs(v), cents = u === '$' && a < 1e5 && Math.round(a * 100) % 100, s = a.toLocaleString('en-US', { minimumFractionDigits: cents ? 2 : 0, maximumFractionDigits: cents || a < 100 && a % 1 ? 2 : 0 }); return (v < 0 ? '-' : '') + (u === '$' ? '$' : '') + s + (u === '%' ? '%' : u && u !== '$' ? ' ' + u : ''); };
/** https only, no name or password inside; anything else is null */
const https = (u) => { try { const x = new URL(str(u).trim()); return x.protocol === 'https:' && !x.username && !x.password ? x : null; } catch (e) { return null; } };
const hostOf = (x) => x.hostname.replace(/^www\./, '');
const pic = (u) => /^(data:image\/[a-z0-9.+-]+[;,]|blob:)/i.test(str(u).trim());

/* ------------------------------------------------------------------ text -> blocks */
const FENCE = /^\s{0,8}(`{3,}|~{3,})\s*([^\s`]*)[^`]*$/, HEAD = /^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$/, RULE = /^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$/, ITEM = /^(\s*)(?:([-*+•])|(\d{1,3})[.)])\s+(.*)$/, QUOTE = /^ {0,3}>\s?(.*)$/;
const SEP = /^\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?\s*$/, MOPEN = /^\s*(\$\$|\\\[)/;
/** a last line that may still become a mark: it waits out of sight */
const PEND = /^\s*(?:`{1,2}|`{3,}[^`]*|~{2,}.*|#{1,6}\s*|[-+•*_]{1,3}\s*|\d{1,3}[.)]?\s*|(?:[-*_]\s*){2,}|>\s*|\|.*|[-:|\s]+|\\\[?|\${1,2})$/;
const cells = (l) => { const out = []; let b = '', tick = false; l = l.trim().replace(/^\|/, ''); for (let i = 0; i < l.length; i++) { const c = l[i]; if (c === '\\' && l[i + 1] === '|') { b += '|'; i++; } else if (c === '`') { tick = !tick; b += c; } else if (c === '|' && !(tick && l.indexOf('`', i) > 0)) { out.push(b.trim()); b = ''; } else b += c; } if (b.trim()) out.push(b.trim()); return out; };

function parse(src, from, live) {
  const out = [], n = src.length; let i = from;
  const end = (p) => { const e = src.indexOf('\n', p); return e < 0 ? n : e; };
  const starts = (L, e) => FENCE.test(L) || HEAD.test(L) || ITEM.test(L) || QUOTE.test(L) || RULE.test(L) || MOPEN.test(L) || table(L, e);
  const table = (L, e) => { if (L.indexOf('|') < 0) return false; if (e >= n) return live && /^\s*\|/.test(L); const e2 = end(e + 1), S = src.slice(e + 1, e2); return (S.indexOf('|') >= 0 || /^\s*\|/.test(L)) && SEP.test(S) || (live && /^\s*\|/.test(L) && e + 1 >= n); };
  const add = (b) => { b.s = src.slice(b.a, b.b); b.live = false; out.push(b); };
  while (i < n) {
    const a = i; let e = end(i), L = src.slice(i, e), m;
    if (!L.trim()) { i = e + 1; continue; }
    if ((m = FENCE.exec(L))) {
      const close = new RegExp('^\\s*' + (m[1][0] === '`' ? '`' : '~') + '{' + m[1].length + ',}\\s*$'), pad = /^\s*/.exec(L)[0].length, body = []; let open = true; i = e + 1;
      while (i < n) { e = end(i); L = src.slice(i, e); i = e + 1; if (close.test(L)) { open = false; break; } body.push(pad ? L.replace(new RegExp('^\\s{0,' + pad + '}'), '') : L); }
      add({ k: 'code', a, b: Math.min(i, n), lang: m[2], lines: body, open }); continue;
    }
    if ((m = MOPEN.exec(L))) {
      const close = m[1] === '$$' ? '$$' : '\\]', s0 = i + m[0].length, c = src.indexOf(close, s0), blank = src.indexOf('\n\n', s0), ok = c >= 0 && (blank < 0 || c < blank || m[1] !== '$$');
      const e2 = ok ? c + 2 : blank < 0 || live && c < 0 ? n : blank, tail = ok ? src.slice(e2, end(e2)).trim() : '';
      if (!tail || /^[.,;]$/.test(tail)) { i = ok ? end(e2) + 1 : e2; add({ k: 'math', a, b: Math.min(i, n), t: src.slice(s0, ok ? c : e2).trim() }); continue; }
    }
    if ((m = HEAD.exec(L))) { i = e + 1; add({ k: 'head', a, b: Math.min(i, n), lv: m[1].length, t: m[2] }); continue; }
    if (RULE.test(L)) { i = e + 1; add({ k: 'rule', a, b: Math.min(i, n) }); continue; }
    if (QUOTE.test(L)) { const q = []; while (i < n) { e = end(i); m = QUOTE.exec(src.slice(i, e)); if (!m) break; q.push(m[1].replace(/^\s*[-*+]\s+/, '• ').replace(/^#{1,6}\s+/, '')); i = e + 1; } add({ k: 'quote', a, b: Math.min(i, n), t: q.join('\n').trim() }); continue; }
    if (ITEM.test(L)) { i = list(a, add); continue; }
    if (table(L, e)) {
      const rows = [cells(L)]; let al = []; i = e + 1; if (i < n) { e = end(i); al = cells(src.slice(i, e)).map((c) => (/^:.*:$/.test(c) ? 'c' : /:$/.test(c) ? 'r' : /^:/.test(c) ? 'l' : '')); i = e + 1; }
      while (i < n) { e = end(i); L = src.slice(i, e); if (!L.trim() || L.indexOf('|') < 0) break; rows.push(cells(L)); i = e + 1; }
      add({ k: 'table', a, b: Math.min(i, n), rows, al }); continue;
    }
    const p = [L]; i = e + 1;
    while (i < n) { e = end(i); L = src.slice(i, e); if (!L.trim() || starts(L, e)) break; p.push(L); i = e + 1; }
    add({ k: 'p', a, b: Math.min(i, n), t: p.map((x) => x.trim()).join('\n') });
  }
  function list(a, put) {
    const top = []; let base = -1, ord = null, j = a, last = null, stop = a;
    while (j < n) {
      const e = end(j), L = src.slice(j, e);
      if (!L.trim()) { let q = e + 1; while (q < n && !src.slice(q, end(q)).trim()) q = end(q) + 1; if (q >= n) break; const N = src.slice(q, end(q)), mm = ITEM.exec(N); if (RULE.test(N) || !(mm && (mm[1].length >= base + 2 || !!mm[3] === ord) || !mm && /^\s{2,}\S/.test(N) && !FENCE.test(N))) break; j = q; continue; }
      const m = RULE.test(L) ? null : ITEM.exec(L);
      if (m) {
        const ind = m[1].replace(/\t/g, '    ').length, o = !!m[3]; if (base < 0) { base = ind; ord = o; }
        if (ind >= base + 2 && top.length) { const P = top[top.length - 1]; if (!P.sub.length) P.so = o; last = { o, n: +m[3] || 0, t: m[4], sub: [] }; P.sub.push(last); } else { if (o !== ord) break; last = { o, n: +m[3] || 0, t: m[4], sub: [] }; top.push(last); }
      } else { if (!last || FENCE.test(L) || HEAD.test(L) || QUOTE.test(L) || RULE.test(L) || MOPEN.test(L) || table(L, e)) break; last.t += '\n' + L.trim(); }
      j = e + 1; stop = j;
    }
    for (const t of top) t.key = t.t + '\u0001' + t.sub.map((x) => x.t).join('\u0001');
    put({ k: 'list', a, b: Math.min(stop, n), o: ord, items: top }); return stop;
  }
  return out;
}

/* ------------------------------------------------------------------ the first line: how far does the first sentence go */
const ABBR = /(?:^|[\s(])(?:mr|mrs|ms|dr|st|vs|etc|no|approx|inc|ltd|jr|sr|e\.g|i\.e|a\.m|p\.m|u\.s|[a-z]|jan|feb|mar|apr|jun|jul|aug|sept?|oct|nov|dec)\.$/i;
const bare = (s) => s.replace(/!?\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/\*\*|__|`|~~/g, '').replace(/https:\/\/(?:www\.)?([^\s/]+)\S*/g, '$1');
const even = (s) => (s.split('**').length & 1) && (s.split('`').length & 1) && s.split('[').length === s.split(']').length && (s.replace(/\*\*/g, '').split('*').length & 1);
function sentence(s) {
  const re = /[.!?…]+["'”’)\]*_]*(?=\s)|\n/g; let m;
  while ((m = re.exec(s))) { const nl = m[0] === '\n', e = nl ? m.index : m.index + m[0].length, h = s.slice(0, e); if (!nl && (ABBR.test(h) && !/\n/.test(s[e]) || /^\s+[a-z]/.test(s.slice(e, e + 4)))) continue; if (even(h)) return e; if (bare(h).length > SMALL) return -1; }
  return -1;
}

/* ------------------------------------------------------------------ words -> small nodes; `live` = this is the end of a text that still grows */
const ESC = /[\\`*_{}[\]()#+\-.!|$~>"<]/, PLAIN = /[^\\`*_~[!<$h\n]+/y;
const SCHEME = /^([a-z][a-z0-9+.-]*):/i;
function moneyOrMath(s, i, live) {                                       // $..$ is maths only when it looks like it: "$5 and $10" never is
  const c = s[i + 1]; if (!c || /\s/.test(c)) return null;
  let j = i + 1; while (j < s.length && s[j] !== '\n' && !(s[j] === '$' && s[j - 1] !== '\\')) j++;
  const shut = s[j] === '$', t = s.slice(i + 1, j); if (t.length > 300) return null;
  const words = t.replace(/\\(?:text|mathrm|operatorname|mathbf|textbf)\s*\{[^}]*\}?/g, '').replace(/\\[a-zA-Z]+/g, ''), plain = /[A-Za-z]{3,}/.test(words);
  if (shut) { if (/\s$/.test(t) || /\d/.test(s[j + 1] || '') || plain) return null; const amount = /^[\d.,]+\s*(?:[kKmMbBtT%]|bn|mn)?(?:[\s,.;:/+-]|$)/.test(t); if (/\\[a-zA-Z]|\^|_\{?\w|=/.test(t) ? amount && !/\\[a-zA-Z]|\^|=/.test(t) : amount || !/^[^A-Za-z]*[A-Za-z](?:[^A-Za-z]|$)/.test(t) && !/^[A-Za-z]{1,2}$/.test(t)) return null; return { t, e: j + 1 }; }
  if (!live || plain || j < s.length || !(/^[A-Za-z\\({|-]/.test(t) || /^\d+[a-zA-Z^\\]/.test(t) && !/^\d+(?:[kKmMbBtT]|bn|mn)\b/.test(t)) || /^[A-Z]{2}/.test(t)) return null;
  return { t, e: s.length };
}
function link(label, url, deep) {
  const x = https(url); if (x) { const l = label.trim(); return [{ t: 'a', href: x.href, c: !l || /^https?:\/\//i.test(l) ? [{ t: 'x', s: hostOf(x) }] : inline(l, false, true) }]; }
  const m = SCHEME.exec(url.trim()), c = inline(label, false, true); if (m && /^(mailto|tel)$/i.test(m[1])) { const to = url.trim().slice(m[0].length).split('?')[0]; if (to && label.indexOf(to) < 0) c.push({ t: 'x', s: (label.trim() ? ' (' + to + ')' : to) }); } return c;
}
function inline(s, live, inLink) {
  if (live) s = s.replace(/(?:[*_~`$]+|\\|!?\[)$/, '');
  const out = [], n = s.length; let buf = '', i = 0;
  const flush = () => { if (buf) { const l = out[out.length - 1]; if (l && l.t === 'x') l.s += buf; else out.push({ t: 'x', s: buf }); buf = ''; } }, put = (...v) => { flush(); for (const x of v) { const l = out[out.length - 1]; if (x.t === 'x' && l && l.t === 'x') l.s += x.s; else out.push(x); } };
  while (i < n) {
    PLAIN.lastIndex = i; const g = PLAIN.exec(s); if (g) { buf += g[0]; i += g[0].length; if (i >= n) break; }
    const c = s[i], prev = i ? s[i - 1] : '';
    if (c === '\n') { buf = buf.replace(/ +$/, ''); put({ t: 'n' }); i++; while (s[i] === ' ') i++; continue; }
    if (c === '\\') {
      const o = s[i + 1]; if (o === '(' || o === '[') { const q = s.indexOf(o === '(' ? '\\)' : '\\]', i + 2); if (q > 0) { put({ t: 'm', s: s.slice(i + 2, q) }); i = q + 2; continue; } if (live) { put({ t: 'm', s: s.slice(i + 2) }); break; } }
      if (o && ESC.test(o)) { buf += o; i += 2; continue; } buf += c; i++; continue;
    }
    if (c === '`') {
      let k = 1; while (s[i + k] === '`') k++; const q = s.indexOf('`'.repeat(k), i + k); if (q > 0) { put({ t: 'c', s: s.slice(i + k, q).replace(/^ (.+) $/, '$1') }); i = q + k; continue; }
      if (live) { if (s.slice(i + k)) put({ t: 'c', s: s.slice(i + k) }); break; } buf += '`'.repeat(k); i += k; continue;
    }
    if (c === '*' || c === '_' || c === '~') {
      let k = 1; while (s[i + k] === c) k++; const run = k, nx = s[i + k] || ''; k = Math.min(k, 3); const word = /[\p{L}\p{N}]/u.test(prev);
      if (run <= 3 && nx && !/\s/.test(nx) && (c === '~' ? k === 2 : c === '_' || k === 1 ? !word : !(word && /\d/.test(nx)))) {
        const mark = c.repeat(k); let q = i + k, hit = -1;
        while (q < n) { const d = s[q]; if (d === '\\') { q += 2; continue; } if (d === '`') { const z = s.indexOf('`', q + 1); if (z < 0) break; q = z + 1; continue; } if (d === c) { let r = 1; while (s[q + r] === c) r++; const fits = k === 1 ? r === 1 || r === 3 : r >= k; if (fits && !/\s/.test(s[q - 1]) && q > i + k - 1 && !(c === '_' && /[\p{L}\p{N}]/u.test(s[q + r] || ''))) { hit = r > k ? q + r - k : q; break; } q += r; continue; } q++; }
        if (hit > 0 || live && !(word && k > 1)) { const kids = inline(s.slice(i + k, hit > 0 ? hit : n), hit < 0, inLink); if (kids.length) put(k === 3 ? { t: 'b', c: [{ t: 'i', c: kids }] } : { t: c === '~' ? 's' : k === 2 ? 'b' : 'i', c: kids }); i = hit > 0 ? hit + k : n; continue; }
      }
      buf += c.repeat(run); i += run; continue;
    }
    if (c === '[' || c === '!' && s[i + 1] === '[') {
      const a = i + (c === '!' ? 2 : 1); let q = a, d = 1; while (q < n && s[q] !== '\n') { if (s[q] === '[') d++; else if (s[q] === ']' && !--d) break; q++; }
      if (!inLink && s[q] === ']' && s[q + 1] === '(') { let z = q + 2, p = 1; while (z < n && s[z] !== '\n') { if (s[z] === '(') p++; else if (s[z] === ')' && !--p) break; z++; } if (s[z] === ')') { put(...link(s.slice(a, q), s.slice(q + 2, z).trim().replace(/\s+["'(].*$/, '').replace(/^<|>$/g, ''))); i = z + 1; continue; } if (live && z >= n) { put({ t: 'a', href: '', c: inline(s.slice(a, q), false, true) }); break; } }
      if (s[q] === ']' && c === '[' && /^\d{1,2}$/.test(s.slice(a, q)) && !/[\w\])]/.test(prev) && (q + 1 < n || !live)) { put({ t: 'r', s: s.slice(a, q) }); i = q + 1; continue; }
      if (!inLink && live && (q >= n || q === n - 1) && n - a < 240) { put({ t: 'a', href: '', c: inline(s.slice(a, q), q >= n, true) }); break; }
      buf += c === '!' ? '![' : '['; i = a; continue;
    }
    if (c === '<') { const m = /^<(?:br\s*\/?|(https:\/\/[^\s>]+))>/i.exec(s.slice(i, i + 600)); if (m) { if (m[1]) put(...link('', m[1])); else put({ t: 'n' }); i += m[0].length; continue; } if (live && /^<(?:b|br|br\s*\/?|h|ht|htt|https?|https?:\S*)?$/.test(s.slice(i))) break; buf += c; i++; continue; }
    if (c === '$') {
      if (s[i + 1] === '$') { const q = s.indexOf('$$', i + 2); if (q > i + 2) { put({ t: 'm', s: s.slice(i + 2, q) }); i = q + 2; continue; } if (live && q < 0 && n > i + 2) { put({ t: 'm', s: s.slice(i + 2) }); break; } buf += '$$'; i += 2; continue; }
      const m = moneyOrMath(s, i, live); if (m) { put({ t: 'm', s: m.t }); i = m.e; continue; } buf += c; i++; continue;
    }
    if (c === 'h' && !inLink && !/\w/.test(prev)) {
      const m = /^https:\/\/[^\s<>"'`|*]+/i.exec(s.slice(i, i + 2100));
      if (m) { let u = m[0].replace(/[.,;:!?…]+$/, ''); while (/\)$/.test(u) && u.split('(').length < u.split(')').length) u = u.slice(0, -1); if (live && i + m[0].length >= n) break; if (https(u)) { put(...link('', u)); i += u.length; continue; } }
      else if (live && /^h(?:t(?:t(?:ps?(?::\/{0,2})?)?)?)?$/.test(s.slice(i)) && n - i > 3) break;
    }
    buf += c; i++;
  }
  flush(); return out;
}

/* ------------------------------------------------------------------ simple maths: TeX-like words -> clean text with raised, lowered and stacked parts */
const SYM = { alpha: 'α', beta: 'β', gamma: 'γ', delta: 'δ', epsilon: 'ε', varepsilon: 'ε', zeta: 'ζ', eta: 'η', theta: 'θ', iota: 'ι', kappa: 'κ', lambda: 'λ', mu: 'μ', nu: 'ν', xi: 'ξ', pi: 'π', rho: 'ρ', sigma: 'σ', tau: 'τ', phi: 'φ', varphi: 'φ', chi: 'χ', psi: 'ψ', omega: 'ω', Gamma: 'Γ', Delta: 'Δ', Theta: 'Θ', Lambda: 'Λ', Pi: 'Π', Sigma: 'Σ', Phi: 'Φ', Psi: 'Ψ', Omega: 'Ω',
  infty: '∞', sum: '∑', prod: '∏', int: '∫', partial: '∂', nabla: '∇', circ: '°', degree: '°', prime: '′', ldots: '…', dots: '…', cdots: '…', forall: '∀', exists: '∃', emptyset: '∅', angle: '∠', ell: 'ℓ', hbar: 'ħ', langle: '⟨', rangle: '⟩', lfloor: '⌊', rfloor: '⌋', lceil: '⌈', rceil: '⌉', mid: '|', vert: '|', colon: ':' };
const REL = { times: '×', cdot: '·', div: '÷', pm: '±', mp: '∓', leq: '≤', le: '≤', geq: '≥', ge: '≥', neq: '≠', ne: '≠', approx: '≈', sim: '∼', equiv: '≡', propto: '∝', to: '→', rightarrow: '→', leftarrow: '←', Rightarrow: '⇒', implies: '⇒', iff: '⇔', Leftrightarrow: '⇔', in: '∈', notin: '∉', subset: '⊂', subseteq: '⊆', cup: '∪', cap: '∩', land: '∧', lor: '∨', ll: '≪', gg: '≫', mapsto: '↦' };
const OP = { '+': '+', '-': '−', '=': '=', '<': '<', '>': '>', '*': '·' };
function maths(s) {
  let i = 0, small = 0;
  const T = (out, x) => { const l = out[out.length - 1]; if (typeof l === 'string') out[out.length - 1] = l + x; else out.push(x); };
  const op = (out, o) => { const l = out[out.length - 1], t = typeof l === 'string' ? l.trimEnd() : l ? 'x' : ''; T(out, small || !t || /[+−=<>·×÷±≤≥≈≠→⇒∈(\[{,|]$/.test(t) ? o : ' ' + o + ' '); };
  const raw = () => { while (s[i] === ' ') i++; if (s[i] !== '{') return s[i] ? s[i++] : ''; let d = 1, b = ''; i++; while (i < s.length) { const c = s[i++]; if (c === '{') d++; else if (c === '}' && !--d) break; b += c; } return b; };
  const arg = () => { while (s[i] === ' ') i++; if (s[i] === '{') { i++; const g = run('}'); i++; return g; } const o = []; if (s[i] === '\\') cmd(o); else if (s[i]) T(o, OP[s[i]] || s[i]), i++; return o; };
  const wrap = (c, kids, tag) => { const e = el(tag || 'span', c); e.append(...kids); return e; };
  function cmd(out) {
    const m = /^\\([a-zA-Z]+)\*?/.exec(s.slice(i, i + 40)); if (!m) { const c = s[i + 1] || ''; i += 2; if (c === '\\') out.push(el('br')); else if (/[,;: ]/.test(c)) T(out, ' '); else if (c && c !== '!') T(out, c); return; }
    const w = m[1]; i += m[0].length;
    if (/^[dtc]?frac$/.test(w)) { const a = arg(), b = arg(); if (a.length || b.length) out.push(wrap('fa-fr', [wrap('', a), wrap('', b)])); return; }
    if (w === 'sqrt') { let r = ''; if (s[i] === '[') { const q = s.indexOf(']', i); r = s.slice(i + 1, q < 0 ? s.length : q); i = q < 0 ? s.length : q + 1; } if (r) out.push(el('sup', '', r)); T(out, '√'); out.push(wrap('fa-rt', arg())); return; }
    if (/^(text|mathrm|mathbf|mathit|textbf|textit|mathsf|operatorname|mathcal|mathbb)$/.test(w)) { T(out, raw().replace(/\\([%$#&_])/g, '$1')); return; }
    if (/^(hat|bar|vec|tilde|overline|dot)$/.test(w)) { const a = arg(); out.push(...a); if (a.length === 1 && a[0].length === 1) T(out, { hat: '\u0302', bar: '\u0304', overline: '\u0304', vec: '\u20d7', tilde: '\u0303', dot: '\u0307' }[w]); return; }
    if (w === 'boxed') { out.push(...arg()); return; }
    if (w === 'begin' || w === 'end') { raw(); return; } if (/^(left|right|big|Big|bigg|Bigg|displaystyle|limits|quad|qquad)$/.test(w)) { if (/quad/.test(w)) T(out, '   '); else if (s[i] === '.') i++; return; }
    if (/^(sum|prod)$/.test(w) && !small) { let up = null, lo = null, g; while ((g = /^\s*([_^])/.exec(s.slice(i, i + 4)))) { i += g[0].length; small++; if (g[1] === '^') up = arg(); else lo = arg(); small--; } if (up || lo) { out.push(wrap('fa-lim', [wrap('', up || []), el('b', '', SYM[w]), wrap('', lo || [])])); return; } }
    if (REL[w]) return op(out, REL[w]); if (SYM[w]) { T(out, SYM[w]); return; } T(out, /^(sin|cos|tan|log|ln|exp|lim|max|min|mod|det|arg)$/.test(w) ? w + '\u2009' : w);
  }
  function run(stop) {
    const out = [];
    while (i < s.length) {
      const c = s[i]; if (c === stop) break;
      if (c === '\\') { cmd(out); continue; } i++;
      if (c === '^' || c === '_') { small++; const a = arg(); small--; if (a.length === 1 && a[0] === '°') T(out, '°'); else if (a.length) out.push(wrap('', a, c === '^' ? 'sup' : 'sub')); continue; }
      if (c === '{') { out.push(...run('}')); i++; continue; } if (c === '}' || c === '&' || c === '$' || c === '\n') continue; if (c === ' ') { const l = out[out.length - 1]; if (typeof l === 'string' && /,$/.test(l)) T(out, ' '); continue; }
      if (c === '~') T(out, ' '); else if (c === "'") T(out, '′'); else if (OP[c]) op(out, OP[c]); else T(out, c);
    }
    return out;
  }
  return run(null);
}

/* ------------------------------------------------------------------ a little colour in code: strings, comments, words of the language */
const KW = new Set('and as assert async await break case catch class const continue def default del do elif else enum except export extends false False finally fn for from func function global if import in interface is lambda let match new nil None not null or package pass private protected public raise return self static struct super switch this throw true True try type undefined use using var void while with yield SELECT FROM WHERE JOIN LEFT ON GROUP ORDER BY LIMIT INSERT INTO UPDATE SET DELETE CREATE TABLE AND OR NOT NULL AS then fi done echo select where join group order by'.split(' '));
const TOK = /(\/\*.*?(?:\*\/|$))|(\/\/.*$|#.*$|--\s.*$)|("(?:\\.|[^"\\])*"?|'(?:\\.|[^'\\])*'?|`(?:\\.|[^`\\])*`?)|(\b\d[\w.]*)|([A-Za-z_]\w*)|(\s+|.)/g;
function colour(box, s, lang, inside) {
  box.replaceChildren(); let st = inside; const add = (c, t) => { if (!t) return; const l = box.lastChild; if (!c && l && l.nodeType === 3) l.data += t; else box.append(c ? el('span', c, t) : t); };
  if (!lang || /^(text|txt|plain|plaintext|md|markdown|console|output|log)$/i.test(lang)) { add('', s); return false; }
  if (st) { const q = s.indexOf('*/'); if (q < 0) { add('fa-kc', s); return true; } add('fa-kc', s.slice(0, q + 2)); s = s.slice(q + 2); st = false; }
  const hash = /^(py|python|sh|bash|zsh|shell|ruby|rb|ya?ml|toml|r|perl|make|dockerfile|ini|powershell|ps1)$/i.test(lang), dash = /^(sql|lua|haskell)$/i.test(lang); TOK.lastIndex = 0; let m;
  while ((m = TOK.exec(s))) {
    if (!m[0]) break; if (m[1] && !hash) { add('fa-kc', m[1]); if (!/\*\/$/.test(m[1])) st = true; continue; }
    if (m[1] || m[2]) { const t = m[0], ok = t[0] === '#' ? hash : t[0] === '-' ? dash : !hash && s[m.index - 1] !== ':'; if (ok) { add('fa-kc', t); continue; } add('', t[0]); TOK.lastIndex = m.index + 1; continue; }
    if (m[3]) add('fa-ks', m[3]); else if (m[4]) add('fa-kn', m[4]); else if (m[5]) add(KW.has(m[5]) ? 'fa-kk' : '', m[5]); else add('', m[0]);
  }
  return st;
}

/* ------------------------------------------------------------------ numbers as a picture, the October way */
export function visual(v) {
  if (!v || typeof v !== 'object') return null; const D = v.data || {}, u = str(v.unit), box = el('figure', 'fa-v fa-v-' + str(v.kind).replace(/\W/g, '')), cap = el('figcaption', 'fa-vt', str(v.title)); if (v.title) box.append(cap);
  const big = (n, l) => { const p = el('p', 'fa-vbig'); p.append(el('b', '', n), ' ', el('span', '', l)); box.append(p); }, ends = (...x) => { const p = el('p', 'fa-vk'); p.append(...x.map((t) => el('span', '', t))); box.append(p); };
  const bar = (w, neg, i) => { const b = el('span', 'fa-vb' + (neg ? ' fa-neg' : '')), c = el('i'), f = el('b'); c.style.width = Math.max(1.5, Math.min(100, w || 0)) + '%'; f.style.animationDelay = (i || 0) * 60 + 'ms'; c.append(f); b.append(c); return b; };
  const pairs = (L) => arr(L).map((x) => (Array.isArray(x) ? [str(x[0]), x[1]] : [str(x && (x.name != null ? x.name : x.label)), x && x.value])).filter((x) => num(x[1])).slice(0, 14);
  if (v.kind === 'bars' || v.kind === 'split' || v.kind === 'compare') {
    const I = pairs(D.items || D.parts), split = v.kind === 'split'; if (!I.length) return null; const tot = split ? I.reduce((s, x) => s + Math.abs(x[1]), 0) : Math.max(...I.map((x) => Math.abs(x[1])));
    if (I.length > 1 && !split) { const t = I.reduce((a, x) => (x[1] > a[1] ? x : a)); big(fmt(t[1], u), t[0]); }
    const g = el('div', 'fa-vg'); I.forEach(([l, n], i) => g.append(el('span', 'fa-vl', l), bar(tot ? 100 * Math.abs(n) / tot : 0, n < 0, i), el('b', 'fa-vn', split && u !== '%' && tot ? fmt(n, u) + ' · ' + Math.round(100 * Math.abs(n) / tot) + '%' : fmt(n, u)))); box.append(g);
  } else if (v.kind === 'path') {
    if (![D.start, D.now, D.goal].every(num)) return null; const lo = Math.min(D.start, D.now, num(D.floor) ? D.floor : D.start), p = (x) => Math.max(0, Math.min(100, 100 * (x - lo) / ((D.goal - lo) || 1)));
    big(fmt(D.now, u), 'now'); const b = bar(p(D.now), false, 0), m = el('u'); m.style.left = p(D.now) + '%'; b.classList.add('fa-vw'); b.append(m); box.append(b); ends((num(D.floor) ? 'Floor ' + fmt(D.floor, u) : 'Start ' + fmt(D.start, u)), 'Goal ' + fmt(D.goal, u));
  } else if (v.kind === 'gauge') {
    if (![D.value, D.min, D.max].every(num)) return null; const N = 41, w = Math.max(0, Math.min(1, (D.value - D.min) / ((D.max - D.min) || 1))), s = svg('svg', { viewBox: '0 0 200 108', 'aria-hidden': 'true' });
    for (let i = 0; i < N; i++) { const on = i / (N - 1) <= w + 1e-9, a = Math.PI * (1 - i / (N - 1)), r = on ? 76 : 80, t = svg('line', { x1: 100 + Math.cos(a) * r, y1: 100 - Math.sin(a) * r, x2: 100 + Math.cos(a) * 92, y2: 100 - Math.sin(a) * 92, class: on ? 'fa-on' : '' }); if (on) t.style.animationDelay = i * 12 + 'ms'; s.append(t); }
    const d = el('div', 'fa-vd'), c = el('p'); c.append(el('b', '', fmt(D.value, u)), el('span', '', str(D.words || 'Now'))); d.append(s, c); box.append(d); ends(fmt(D.min, u), fmt(D.max, u));
  } else if (v.kind === 'line') {
    const P = pairs(arr(D.points).slice(-400)).length ? arr(D.points).filter((x) => Array.isArray(x) && num(x[1])).slice(-400) : []; if (P.length < 2) return null; const ys = P.map((x) => x[1]), a = Math.min(...ys), z = Math.max(...ys), X = (i) => (i / (P.length - 1) * 300).toFixed(1), Y = (y) => (104 - (y - a) / ((z - a) || 1) * 94).toFixed(1), pts = P.map((x, i) => X(i) + ',' + Y(x[1])).join(' '), id = 'fa' + Math.random().toString(36).slice(2, 8), last = ys[ys.length - 1];
    big(fmt(last, u), str(P[P.length - 1][0])); const d = el('div', 'fa-vc'), dot = el('u'); dot.style.top = Y(last) / 110 * 100 + '%';
    d.append(svg('svg', { viewBox: '0 0 300 110', preserveAspectRatio: 'none', role: 'img', 'aria-label': `${str(v.title)}: from ${fmt(ys[0], u)} to ${fmt(last, u)}` }, svg('defs', {}, svg('linearGradient', { id, x1: 0, y1: 0, x2: 0, y2: 1 }, svg('stop', { offset: 0, 'stop-color': '#a855f7', 'stop-opacity': '.34' }), svg('stop', { offset: 1, 'stop-color': '#a855f7', 'stop-opacity': '0' }))), svg('polygon', { points: '0,110 ' + pts + ' 300,110', fill: `url(#${id})` }), svg('polyline', { points: pts })), dot); box.append(d); ends(`${str(P[0][0])} ${fmt(ys[0], u)}`, `Low ${fmt(a, u)}, high ${fmt(z, u)}`);
  } else if (v.kind === 'steps') { const L = arr(D.items).map((x) => str(x && typeof x === 'object' ? x.t : x)).filter(Boolean); if (!L.length) return null; const o = el('ol', 'fa-vs'); for (const t of L.slice(0, 20)) o.append(el('li', '', t)); box.append(o); } else return null;
  if (v.from) box.append(el('p', 'fa-vf', 'From ' + str(v.from))); return box;
}

/* ------------------------------------------------------------------ the view */
export function createAnswer(host, { onAsk, onCopy, onOpen, calm } = {}) {
  const still = () => !!(typeof calm === 'function' ? calm() : calm) || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const S = el('div', 'fa-s'), Q = el('p', 'fa-q'), PH = el('div', 'fa-ph'), ST = el('div', 'fa-st'), BODY = el('div', 'fa-b'), MORE = el('div', 'fa-x'), TOOLS = el('div', 'fa-tools'), ROW = el('div', 'fa-row'), FROM = el('span', 'fa-from'), DOWN = el('button', 'fa-down'), SR = el('p', 'fa-sr'), caret = el('span', 'fa-caret');
  host.classList.add('fa'); S.setAttribute('role', 'group'); S.setAttribute('aria-label', 'Answer'); SR.setAttribute('role', 'status'); SR.setAttribute('aria-live', 'polite'); caret.setAttribute('aria-hidden', 'true'); DOWN.type = 'button'; DOWN.hidden = true; DOWN.setAttribute('aria-label', 'To the newest words');
  DOWN.append(svg('svg', { viewBox: '0 0 16 16', 'aria-hidden': 'true' }, svg('path', { d: 'M8 3v9M4 8.500l4 4 4-4' })));
  const pill = (text, fn, c) => { const b = el('button', c || 'fa-pill', text); b.type = 'button'; b.addEventListener('click', fn); return b; };
  const said = async (b, label, text) => { let ok = true; try { ok = onCopy ? await onCopy(text) : await navigator.clipboard.writeText(text); } catch (e) { ok = false; } if (ok === false) return; label.textContent = 'Copied'; b.dataset.on = '1'; clearTimeout(b.t); b.t = setTimeout(() => { label.textContent = 'Copy'; delete b.dataset.on; }, 1600); };
  const copy = el('button', 'fa-tool fa-copy'), copyL = el('span', '', 'Copy'); copy.type = 'button'; copy.append(svg('svg', { viewBox: '0 0 16 16', 'aria-hidden': 'true' }, svg('path', { d: 'M5.500 5.500h8v8h-8zM10.500 5.500v-3h-8v8h3' })), copyL); copy.addEventListener('click', () => said(copy, copyL, view.text)); TOOLS.append(copy); ROW.append(TOOLS, FROM); ROW.hidden = true;
  S.append(Q, PH, ST, BODY, MORE, ROW); host.append(S, DOWN, SR);

  let whole = '', shown = '', B = [], busy = false, fin = true, lead = '', leadSrc = '', t0 = 0, frame = 0, soon = 0, dirty = false, flushed = false, ms = 0, question = '', steps = [], urls = [], big = null, lit = null, quiet = false, fresh = 0;

  /* ---- words that fade in, folded into plain text when they are there */
  const F = [];
  const fold = (f) => { if (f.x) { if (f.e.parentNode) { f.x.data += f.e.textContent; f.e.remove(); } } else f.e.classList.remove('fa-w'); };
  const settle = (t, all) => { while (F.length && (all || F.length > ALIVE || t - F[0].t > FADE)) fold(F.shift()); };
  function soft(e, x, wait) { e.classList.add('fa-w'); if (wait) e.style.animationDelay = Math.round(wait) + 'ms'; F.push({ e, x, t: now() + (wait || 0) }); }
  function grow(v, d) {                                                  // v.el = <span>text<span fading>..</span></span>
    if (quiet || !d) { if (F.some((f) => f.x === v.x)) settle(0, true); v.x.data += d; return; }
    const w = d.match(/\s*\S+|\s+$/g) || [d], per = Math.max(1, Math.ceil(w.length / 14)); for (let i = 0, g = 0; i < w.length; i += per, g++) { const e = el('span', '', w.slice(i, i + per).join('')); v.el.append(e); soft(e, v.x, g * 24); }
  }
  /* ---- small nodes: keep what is the same, grow what grew */
  const TAG = { x: 'span', b: 'strong', i: 'em', s: 'del', c: 'code', a: 'a', n: 'br', m: 'span', r: 'sup' }, CLS = { c: 'fa-c', a: 'fa-a', m: 'fa-m', r: 'fa-r' };
  function href(v) { if (v.href) { v.el.href = v.href; v.el.target = '_blank'; v.el.rel = 'noopener noreferrer'; v.el.title = v.href; } }
  function make(v) { v.el = el(TAG[v.t], CLS[v.t]); if (v.t === 'x' || v.t === 'c') { v.x = document.createTextNode(''); v.el.append(v.x); grow(v, v.s); } else if (v.t === 'm') { v.el.append(...maths(v.s)); v.el.classList.toggle('fa-short', v.s.length < 34); } else if (v.t === 'r') v.el.textContent = v.s; else if (v.c) { if (v.t === 'a') href(v); sync(v.el, [], v.c); } return v.el; }
  function same(o, v) {
    v.el = o.el; if (v.t === 'x' || v.t === 'c') { v.x = o.x; if (v.s === o.s) return; if (v.s.startsWith(o.s)) grow(v, v.s.slice(o.s.length)); else { v.x.data = ''; v.el.replaceChildren(v.x); v.x.data = v.s; } } else if (v.t === 'm' || v.t === 'r') { if (v.s !== o.s) { v.el.replaceChildren(...(v.t === 'm' ? maths(v.s) : [v.s])); if (v.t === 'm') v.el.classList.toggle('fa-short', v.s.length < 34); } } else if (v.c) { if (v.t === 'a' && v.href !== o.href) { if (v.href) href(v); else v.el.removeAttribute('href'); } sync(v.el, o.c, v.c); }
  }
  function sync(box, O, N) { for (let i = 0; i < N.length; i++) { const o = O[i], v = N[i]; if (o && o.t === v.t) same(o, v); else { make(v); if (o) o.el.replaceWith(v.el); else if (i && N[i - 1].el.parentNode === box) N[i - 1].el.after(v.el); else box.prepend(v.el); } } for (let i = N.length; i < O.length; i++) O[i].el.remove(); return N; }
  const words = (o, box, t, live) => { if (o.src === t && o.lv === live && o.v) return; const v = inline(t, live); sync(box, o.v || [], v); o.v = v; o.src = t; o.lv = live; };

  /* ---- blocks */
  const KIND = {
    lead: { make: () => el('p', 'fa-lead'), put: (b) => words(b.m, b.el, b.t, b.live) },
    p: { make: () => el('p', 'fa-p'), put: (b) => words(b.m, b.el, b.t, b.live) },
    head: { make: (b) => el(b.lv < 3 ? 'h3' : 'h4', 'fa-h'), put: (b) => words(b.m, b.el, b.t, b.live) },
    quote: { make: () => el('blockquote', 'fa-quote'), put: (b) => words(b.m, b.el, b.t, b.live) },
    rule: { make: () => el('hr', 'fa-hr'), put() {} },
    math: { make: () => el('div', 'fa-math'), put: (b) => b.el.replaceChildren(...maths(b.t)) },
    list: { make: (b) => el(b.o ? 'ol' : 'ul', 'fa-l'), put(b) { rows(b.m, b.el, b.items, b.live, 0); b.at = b.m.last; } },
    table: { make() { const w = el('div', 'fa-t'), s = el('div', 'fa-ts'), t = el('table'), h = el('thead'), d = el('tbody'); t.append(h, d); s.append(t); w.append(s, el('i', 'fa-go')); s.addEventListener('scroll', () => wide(w, s), { passive: true }); return w; }, put: table },
    code: { make(b) { const w = el('div', 'fa-code'), h = el('div', 'fa-ch'), l = el('span', 'fa-lang'), c = el('button', 'fa-tool fa-cc'), t = el('span', '', 'Copy'), p = el('pre'), k = el('code'); c.type = 'button'; c.append(t); c.setAttribute('aria-label', 'Copy the code'); c.addEventListener('click', () => said(c, t, b.m.text || '')); h.append(l, c); p.append(k); p.tabIndex = 0; w.append(h, p); return w; }, put: code },
  };
  function rows(m, box, items, live, deep) {
    const R = m.rows || (m.rows = []); m.last = null;
    items.forEach((it, i) => {
      let r = R[i]; const lv = live && i === items.length - 1, key = (it.key || it.t) + (lv ? '\u0002' : '');
      if (!r) { r = R[i] = { li: el('li'), tx: el('span', 'fa-i'), m: {} }; r.li.append(r.tx); box.append(r.li); if (!quiet) soft(r.li, null, 0); }
      if (r.key !== key || r.n !== it.n) {
        const box2 = /^\[([ xX])\]\s+/.exec(it.t); if (box2) r.li.dataset.box = box2[1] === ' ' ? '0' : '1'; else delete r.li.dataset.box;
        if (it.o) { r.li.value = it.n; r.li.dataset.n = it.n; } words(r.m, r.tx, box2 ? it.t.slice(box2[0].length) : it.t, lv && !it.sub.length);
        if (it.sub.length && !deep) { if (!r.sub || r.so !== it.so) { if (r.sub) r.sub.remove(); r.sub = el(it.so ? 'ol' : 'ul', 'fa-l'); r.so = it.so; r.sm = {}; r.li.append(r.sub); } rows(r.sm, r.sub, it.sub, lv, 1); } else if (r.sub) { r.sub.remove(); r.sub = null; }
        r.key = key; r.n = it.n;
      }
      if (lv) m.last = it.sub.length && r.sm && r.sm.last || r.tx;
    });
    while (R.length > items.length) R.pop().li.remove();
  }
  const NUMB = /^[-+−(]?\s*[$€£]?\s*\d[\d,.]*\s*(?:%|x|R|[kKMB]|bn|pts?|ms|s|h|min|GB|MB)?\)?$/;
  const wide = (w, s) => { const d = s.scrollWidth - s.clientWidth; w.classList.toggle('fa-wide', d > 2); w.classList.toggle('fa-far', d - s.scrollLeft > 4); w.classList.toggle('fa-slid', s.scrollLeft > 2); if (d > 2) s.tabIndex = 0; else s.removeAttribute('tabindex'); };
  function table(b) {
    const m = b.m, t = b.el.querySelector('table'), n = b.rows[0].length, R = m.rows || (m.rows = []), al = [];
    for (let c = 0; c < n; c++) { const V = b.rows.slice(1).map((r) => str(r[c]).replace(/\*\*/g, '').trim()).filter((x) => x && !/^(-|--|n\/a)$/i.test(x)); al[c] = b.al[c] || (c && V.length && V.every((x) => NUMB.test(x)) ? 'r' : ''); if (V.length && V.every((x) => NUMB.test(x))) al[c] += ' fa-num'; }
    b.rows.forEach((r, i) => { let q = R[i]; const key = r.join('\u0001') + '|' + al.join(); if (!q) { q = R[i] = { tr: el('tr'), c: [] }; t.children[i ? 1 : 0].append(q.tr); if (!quiet) soft(q.tr, null, 0); } if (q.key === key) return; q.key = key; for (let c = 0; c < n; c++) { let d = q.c[c]; if (!d) { d = q.c[c] = { el: el(i ? 'td' : 'th'), m: {} }; if (!i) d.el.scope = 'col'; q.tr.append(d.el); } const a = al[c].split(' '); d.el.className = (a[0] ? 'fa-al-' + a[0] : '') + (a[1] ? ' ' + a[1] : ''); const was = quiet; quiet = true; words(d.m, d.el, str(r[c]), false); quiet = was; } while (q.c.length > n) q.c.pop().el.remove(); });
    while (R.length > b.rows.length) R.pop().tr.remove(); m.wide = true;
  }
  function code(b) {
    const m = b.m, k = b.el.querySelector('code'), R = m.rows || (m.rows = []); m.text = b.lines.join('\n'); const lg = b.el.querySelector('.fa-lang'); if (lg.textContent !== (b.lang || 'code')) lg.textContent = b.lang || 'code'; let inn = false;
    b.lines.forEach((s, i) => { let r = R[i]; if (!r) { r = R[i] = { el: el('span', 'fa-ln') }; k.append(r.el); if (!quiet) soft(r.el, null, 0); } if (r.s !== s || r.inn !== inn || r.lg !== b.lang) { r.out = colour(r.el, s, b.lang, inn); r.s = s; r.inn = inn; r.lg = b.lang; } inn = r.out; });
    while (R.length > b.lines.length) R.pop().el.remove(); b.at = R.length ? R[R.length - 1].el : k;
  }
  function build(b) { b.m = {}; b.el = KIND[b.k].make(b); KIND[b.k].put(b); return b.el; }
  const sig = (b) => b.k + (b.k === 'head' ? b.lv < 3 : b.k === 'list' ? b.o : '');
  function patch(o, b) { b.m = o.m; b.el = o.el; b.at = o.at; if (o.s === b.s && o.live === b.live && o.t === b.t && o.open === b.open) return; KIND[b.k].put(b); }

  /* ---- the first line: decided once, then kept */
  function first(P, live) {
    const p = P[0]; if (!p || p.k !== 'p') { if (p) { lead = 'small'; leadSrc = ''; } return P; }
    const closed = P.length > 1 || !live; let e = sentence(p.t); const len = bare(e < 0 ? p.t : p.t.slice(0, e)).length;
    if (lead && leadSrc && !p.t.startsWith(leadSrc.slice(0, 24)) && !leadSrc.startsWith(p.t)) lead = '';           // he wrote another answer: decide again
    if (!lead) { if (e >= 0 || closed) lead = len <= SMALL ? 'big' : 'small'; else if (len > SMALL) lead = 'small'; else if (now() - t0 > 520) lead = 'big'; else { p.k = 'lead'; p.t = ''; p.wait = true; return P; } }
    leadSrc = p.t; if (lead !== 'big') return P;
    const head = { ...p, k: 'lead', t: e < 0 ? p.t : p.t.slice(0, e).trim() }, rest = e < 0 ? '' : p.t.slice(e).trim(); if (!rest) return [head, ...P.slice(1)];
    const raw = whole0.slice(p.a, p.b), at = p.a + Math.max(0, raw.indexOf(rest.split('\n')[0], e)); head.b = at; head.s = head.t; return [head, { ...p, a: at, t: rest, s: rest }, ...P.slice(1)];
  }
  let whole0 = '';
  function hold(s) {                                                     // the last word waits until it is whole: no half word jumps to the next line
    if (!busy) return s; let j = s.length; while (j && !/\s/.test(s[j - 1])) j--; const tail = s.slice(j);
    if (tail && (!flushed && tail.length < 25 || /https?:|\]\(/.test(tail))) s = s.slice(0, j);
    const l = s.lastIndexOf('\n') + 1; return PEND.test(s.slice(l)) ? s.slice(0, l) : s;
  }
  function render() {
    const a = now(); dirty = false; const live = busy, src = hold(whole); let d = 0;
    if (src !== shown || live !== !fin) {
      if (src.startsWith(shown)) d = shown.length; else { const n = Math.min(src.length, shown.length); while (d < n && src.charCodeAt(d) === shown.charCodeAt(d)) d++; }
      let keep = 0; while (keep < B.length && B[keep].b < d) keep++; keep = Math.max(0, Math.min(keep, B.length - 1) - 1); if (keep && B[0].wait) keep = 0; if (keep === 1 && B[0].k === 'lead') keep = lead === 'big' ? 1 : 0;
      whole0 = src; let N = parse(src, keep ? B[keep].a : 0, live); if (!keep) N = first(N, live); if (live && N.length) N[N.length - 1].live = true;
      quiet = still() || src.length - d > 700; fresh = quiet && !still() && !B.length ? 1 : 0;
      const O = B.slice(keep); let z = 0; if (d < shown.length) while (z < O.length && z < N.length && O[O.length - 1 - z].s === N[N.length - 1 - z].s && sig(O[O.length - 1 - z]) === sig(N[N.length - 1 - z]) && O[O.length - 1 - z].t === N[N.length - 1 - z].t) z++;
      const on = O.length - z, nn = N.length - z; let prev = keep ? B[keep - 1].el : null;
      for (let i = 0; i < nn; i++) { const o = i < on ? O[i] : null, b = N[i]; if (o && sig(o) === sig(b)) patch(o, b); else { build(b); if (o) o.el.replaceWith(b.el); else if (prev) prev.after(b.el); else BODY.prepend(b.el); if (fresh && i < 14) { b.el.classList.add('fa-rise'); b.el.style.animationDelay = i * 45 + 'ms'; } } prev = b.el; }
      for (let i = nn; i < on; i++) O[i].el.remove(); for (let i = 0; i < z; i++) patch(O[on + i], N[nn + i]);
      B = B.slice(0, keep).concat(N); shown = src; fin = !live; quiet = false; if (lit && !lit.isConnected) lit = null;
    }
    const L = B[B.length - 1]; if (busy && L) { const at = L.k === 'rule' || L.k === 'table' || L.k === 'math' ? null : L.at || L.el; if (at && at.lastChild !== caret) at.append(caret); else if (!at) caret.remove(); } else caret.remove();
    for (const b of B) if (b.m.wide) { b.m.wide = false; wide(b.el, b.el.firstChild); }
    host.dataset.fa = busy ? 'busy' : B.length === 1 && B[0].k === 'lead' ? 'one' : B.length ? 'long' : ''; follow(true); ms = now() - a;
  }

  /* ---- one frame: words, scroll, edges */
  const tick = () => { frame = 0; const t = now(); if (dirty) render(); settle(t); follow(false); if (busy || F.length || Math.abs(goal() - pos) > 1 && stick && moving) again(); };
  const again = () => { if (!frame) frame = document.hidden ? setTimeout(tick, 120) : requestAnimationFrame(tick); };
  let stick = true, pos = 0, moving = false, touching = false, last = 0, cap = Infinity;
  const goal = () => Math.max(0, Math.min(cap, S.scrollHeight - S.clientHeight));
  function follow() {
    if (stick && moving && !touching) { const g = goal(), d = g - pos; if (d > 0.5) { pos = still() || d > 1400 ? g : Math.min(g, pos + Math.max(1, d * .2)); S.scrollTop = pos; last = S.scrollTop; } else if (d < -1) pos = S.scrollTop; }
    edges();
  }
  const E = { t: -1, b: -1 };
  function edges() {
    const y = S.scrollTop, r = S.scrollHeight - S.clientHeight - y, t = Math.round(Math.min(26, Math.max(0, y))), b = stick && moving && busy ? 0 : Math.round(Math.min(30, Math.max(0, r - 1)));
    if (t !== E.t) S.style.setProperty('--fa-et', (E.t = t) + 'px'); if (b !== E.b) S.style.setProperty('--fa-eb', (E.b = b) + 'px'); const off = stick || r < 40; if (DOWN.hidden !== off) DOWN.hidden = off; const ti = y + r > 2 ? 0 : -1; if (S.tabIndex !== ti) S.tabIndex = ti;
  }
  const letGo = () => { moving = false; if (busy) stick = false; };                // the way back down belongs to words that still come
  S.addEventListener('scroll', () => { const y = S.scrollTop, r = S.scrollHeight - S.clientHeight - y; if (y < last - 1 && r > 2 && y < pos - 1) letGo(); else if (r < 20 && y > last && !stick) { stick = true; moving = busy; pos = y; } if (!stick || !moving) pos = y; last = y; edges(); }, { passive: true });
  S.addEventListener('wheel', (e) => { if (e.deltaY < 0 && S.scrollTop > 0 && !e.ctrlKey && Math.abs(e.deltaY) > Math.abs(e.deltaX)) letGo(); }, { passive: true });
  S.addEventListener('touchstart', () => { touching = true; }, { passive: true }); for (const n of ['touchend', 'touchcancel']) S.addEventListener(n, () => { touching = false; pos = S.scrollTop; if (busy) again(); }, { passive: true });
  S.addEventListener('keydown', (e) => { if (/^(ArrowUp|PageUp|Home)$/.test(e.key) && e.target === S) letGo(); });
  DOWN.addEventListener('click', () => { stick = true; cap = Infinity; pos = S.scrollTop; if (busy) { moving = true; again(); } else S.scrollTo({ top: S.scrollHeight, behavior: still() ? 'auto' : 'smooth' }); edges(); });
  S.addEventListener('click', (e) => { const a = e.target.closest && e.target.closest('a[href]'); if (a && onOpen && onOpen(a.getAttribute('href'))) e.preventDefault(); });
  const RO = typeof ResizeObserver === 'function' ? new ResizeObserver(() => { for (const b of B) if (b.k === 'table') wide(b.el, b.el.firstChild); edges(); }) : null; if (RO) RO.observe(S);

  /* ---- what he does right now */
  function drawStep() {
    const s = steps[steps.length - 1]; ST.hidden = !steps.length; if (!s) { ST.replaceChildren(); return; }
    const open = ST.dataset.open === '1', line = el('p', 'fa-now'), n = busy ? steps.length - 1 : steps.length; line.dataset.kind = s.kind; line.append(el('i', 'fa-dia')); if (busy) { line.append(el('span', still() || s.seen ? '' : 'fa-w', s.text)); s.seen = true; }
    if (n > 0) { const b = pill(n + (n === 1 ? ' step' : ' steps'), () => { ST.dataset.open = ST.dataset.open === '1' ? '0' : '1'; drawStep(); ST.querySelector('.fa-steps').focus(); }, 'fa-steps'); b.setAttribute('aria-expanded', String(open)); line.append(b); }
    ST.dataset.done = busy ? '0' : '1'; ST.replaceChildren(line); if (open && n > 0) { const o = el('ol', 'fa-past'); for (const x of busy ? steps.slice(0, -1) : steps) { const li = el('li', '', x.text); li.dataset.kind = x.kind; o.append(li); } ST.append(o); }
  }

  /* ---- pictures: small in the answer, large over the screen */
  function enlarge(src, alt, back) {
    shut(); const d = el('div', 'fa-big'), i = el('img'), x = el('button', 'fa-close'); d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true'); d.setAttribute('aria-label', alt || 'Picture'); i.src = src; i.alt = alt; x.type = 'button'; x.setAttribute('aria-label', 'Close'); x.append(svg('svg', { viewBox: '0 0 16 16', 'aria-hidden': 'true' }, svg('path', { d: 'M3.500 3.500l9 9M12.500 3.500l-9 9' })));
    if (still()) d.classList.add('fa-calm'); d.append(i, x); if (alt) d.append(el('p', '', alt)); d.addEventListener('click', shut); const key = (e) => { if (e.key === 'Escape') { e.preventDefault(); e.stopImmediatePropagation(); shut(); } else if (e.key === 'Tab') { e.preventDefault(); x.focus(); } }; addEventListener('keydown', key, true); big = { d, key, back }; document.body.append(d); x.focus({ preventScroll: true });
  }
  function shut() { if (!big) return; removeEventListener('keydown', big.key, true); big.d.remove(); const b = big.back; big = null; if (b && b.isConnected) b.focus({ preventScroll: true }); }

  /* ---- the row of sources, doors, next questions */
  function extras(r) {
    MORE.replaceChildren(); const v = visual(r.visual); if (v) MORE.append(v);
    const P = arr(r.pictures).filter((p) => p && pic(p.src)).slice(0, 8); if (P.length) { const g = el('div', 'fa-pics' + (P.length === 1 ? ' fa-solo' : '')); for (const p of P) { const b = el('button', 'fa-pic'), i = el('img'); b.type = 'button'; i.alt = str(p.alt); i.decoding = 'async'; i.src = str(p.src).trim(); b.setAttribute('aria-label', 'Larger: ' + (str(p.alt) || 'picture')); b.append(i); b.addEventListener('click', () => enlarge(i.src, i.alt, b)); g.append(b); } MORE.append(g); }
    const SO = arr(r.sources).map((s) => (typeof s === 'string' ? { title: s } : s)).filter((s) => s && (s.title || s.url)); if (SO.length) {
      const g = el('div', 'fa-src'); SO.forEach((s, i) => { const x = https(s.url), title = str(s.title) || (x ? hostOf(x) : ''), c = el(x ? 'a' : 'span', 'fa-chip'); if (!title && !x) return; if (x) { c.href = x.href; c.target = '_blank'; c.rel = 'noopener noreferrer'; } c.title = title; c.setAttribute('aria-label', `Source ${i + 1}: ${title}${s.age ? ', ' + str(s.age) : ''}`); if (!x) c.setAttribute('role', 'note'); c.append(el('b', '', String(i + 1)), el('span', '', x ? hostOf(x) : title)); if (s.age) c.append(el('small', '', '· ' + str(s.age))); if (i >= 6) c.hidden = true; g.append(c); });
      if (SO.length > 6) { const m = pill('+' + (SO.length - 6), () => { for (const c of g.children) c.hidden = false; m.remove(); edges(); }, 'fa-chip fa-plus'); m.setAttribute('aria-label', `${SO.length - 6} more sources`); g.append(m); } MORE.append(g);
    }
    /* the three emergency numbers, only under the rule's own answer: big, first, never from a text an AI wrote */
    const SOS = r.urgent ? arr(r.links).filter((l) => l && /^(?:tel:(?:911|988|112)|sms:(?:911|988))$/.test(str(l.href))) : []; if (SOS.length) { const g = el('div', 'fa-sos'); for (const l of SOS) { const a = el('a', 'fa-sos1', str(l.label)); a.href = l.href; g.append(a); } MORE.append(g); }
    const LN = arr(r.links).map((l) => ({ x: https(l && l.href), t: str(l && l.label) })).filter((l) => l.x).slice(0, 6); if (LN.length) { const g = el('div', 'fa-links'); for (const l of LN) { const a = el('a', 'fa-pill', l.t || hostOf(l.x)); a.href = l.x.href; a.target = '_blank'; a.rel = 'noopener noreferrer'; g.append(a); } MORE.append(g); }
    const FO = arr(r.follow).map(str).filter((t) => t.trim()).slice(0, 2); if (FO.length) { const g = el('div', 'fa-next'); for (const t of FO) g.append(pill(t, () => onAsk && onAsk(t), 'fa-ask')); MORE.append(g); }
    FROM.textContent = str(r.from); if (!still()) { MORE.classList.remove('fa-rise'); void MORE.offsetWidth; MORE.classList.add('fa-rise'); }
  }
  const flat = (V) => V.map((v) => (v.t === 'n' ? '\n' : v.t === 'a' && v.href ? flat(v.c) + (flat(v.c) === v.href ? '' : ` (${v.href})`) : v.t === 'r' ? `[${v.s}]` : v.c ? flat(v.c) : v.s)).join(''), txt = (t) => flat(inline(str(t), false));
  function plain(t) { const P = parse(t, 0, false); return P.map((b) => (b.k === 'code' ? b.lines.join('\n') : b.k === 'list' ? b.items.map((x) => (x.o ? x.n + '. ' : '- ') + txt(x.t) + x.sub.map((y) => '\n  ' + (y.o ? y.n + '. ' : '- ') + txt(y.t)).join('')).join('\n') : b.k === 'table' ? b.rows.map((r) => r.map(txt).join('\t')).join('\n') : b.k === 'rule' ? '' : b.k === 'math' ? b.t : txt(b.t))).filter(Boolean).join('\n\n'); }
  function glide(box, x0) { if (still() || x0 == null) return; const r = document.createRange(); r.selectNodeContents(box); const d = x0 - r.getBoundingClientRect().left; if (d < -2 && box.animate) box.animate([{ transform: `translateX(${d}px)` }, { transform: 'none' }], { duration: 420, easing: 'cubic-bezier(.2,.8,.2,1)' }); }

  const view = {
    tools: TOOLS, scroller: S,
    get ms() { return ms; },
    get text() { return plain(whole); },
    start(q, { photos } = {}) {
      view.clear(); question = str(q); busy = true; fin = false; t0 = 0; stick = true; moving = true; cap = Infinity; host.dataset.fa = 'busy'; host.classList.toggle('fa-calm', still()); Q.textContent = question; Q.hidden = !question;
      for (const p of arr(photos)) { let u = p && typeof p === 'object' && 'src' in p ? p.src : p; if (typeof Blob === 'function' && u instanceof Blob) { u = URL.createObjectURL(u); urls.push(u); } if (!pic(u)) continue; const b = el('button', 'fa-sq'), i = el('img'); b.type = 'button'; b.setAttribute('aria-label', 'Your photo, larger'); i.alt = ''; i.src = u; b.append(i); b.addEventListener('click', () => enlarge(u, 'Your photo', b)); PH.append(b); } PH.hidden = !PH.firstChild;
    },
    step(s) { if (!s || !s.text) return; const x = { text: str(s.text), kind: str(s.kind || 'think') }, l = steps[steps.length - 1]; if (l && l.text === x.text) return; steps.push(x); drawStep(); again(); },
    words(t, all) { if (!busy) { busy = true; moving = true; } whole = str(t); if (!t0) t0 = now(); dirty = true; flushed = !!all; clearTimeout(soon); soon = setTimeout(() => { if (!busy) return; flushed = true; dirty = true; again(); if (!lead) soon = setTimeout(() => { dirty = true; shown += '\u0000'; again(); }, 320); }, 260); again(); },
    done(r) {
      r = r || {}; if (r.error) return view.error(r.error.text, { retry: r.error.code !== 'cancelled' && r.error.retry !== false }); clearTimeout(soon); const streamed = B.length > 0, one0 = B[0] && B[0].k === 'lead' ? B[0].el : null; let x0 = null; if (one0 && streamed) { const g = document.createRange(); g.selectNodeContents(one0); x0 = g.getBoundingClientRect().left; }
      busy = false; if (!streamed) moving = false; if (r.text != null) whole = str(r.text); render(); drawStep(); if (host.dataset.fa === 'one' && streamed) glide(B[0].el, x0); extras(r); ROW.hidden = !whole.trim();
      if (streamed && stick) { cap = Math.max(pos, BODY.offsetTop + BODY.offsetHeight - S.clientHeight * .55); moving = true; } else { moving = false; } SR.textContent = plain(whole).slice(0, 1200); again(); edges();
    },
    error(t, { retry } = {}) { clearTimeout(soon); busy = false; render(); drawStep(); MORE.replaceChildren(); FROM.textContent = ''; const d = el('div', 'fa-err'); d.append(el('p', '', str(t) || 'That did not work.')); if (retry) d.append(pill('Try again', () => (typeof retry === 'function' ? retry() : onAsk && onAsk(question)))); MORE.append(d); ROW.hidden = !whole.trim(); SR.textContent = str(t); again(); edges(); },
    clear() { clearTimeout(soon); shut(); settle(0, true); F.length = 0; whole = shown = whole0 = ''; B = []; busy = false; fin = true; lead = leadSrc = ''; dirty = false; steps = []; lit = null; question = ''; for (const u of urls.splice(0)) URL.revokeObjectURL(u); BODY.replaceChildren(); MORE.replaceChildren(); PH.replaceChildren(); ST.replaceChildren(); ST.hidden = PH.hidden = Q.hidden = ROW.hidden = true; delete ST.dataset.open; Q.textContent = FROM.textContent = SR.textContent = ''; host.dataset.fa = ''; S.scrollTop = pos = last = 0; stick = true; moving = false; cap = Infinity; edges(); },
    spoken(i, s) {
      const off = () => { if (lit) lit.classList.remove('fa-say'); lit = null; }; if (i == null || i < 0 || !s) return off(); const k = (t) => str(t).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ''), want = k(s).slice(0, 60); if (!want) return off();
      const L = [...BODY.querySelectorAll('.fa-lead,.fa-p,.fa-h,.fa-quote,.fa-i,tr')], at = lit ? L.indexOf(lit) : 0, has = (e) => { const t = k(e.textContent); return t.includes(want) || t.length > 3 && want.startsWith(t); }; const e = L.slice(Math.max(0, at)).find(has) || L.find(has); if (e === lit) return; off(); if (e) { e.classList.add('fa-say'); lit = e; }
    },
  };
  view.clear(); return view;
}
