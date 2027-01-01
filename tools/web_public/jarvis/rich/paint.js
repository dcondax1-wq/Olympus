// THE TREE ON THE SCREEN: parse.js's blocks -> elements, changed in place. A block that did not change is not touched, a line that grew only gets its new words (they come in with light), so nothing jumps or flickers
// while the words arrive.   createPaint(host, { motion }) -> { draw(blocks, { open, sources, far }), clear() }      Words go in as text only; a link opens in a new tab and is https, mail or a phone number.
import { lines, nameOf } from './code.js?v=1';
import { mathml } from './tex.js?v=1';
import { textOf } from './parse.js?v=1';
import { chartOf, flowOf, drawLine, drawFlow, fmt, spoken } from './draw.js?v=1';
const D = typeof document === 'undefined' ? null : document;
const h = (tag, cls, at, ...kids) => ({ tag, cls: cls || '', at: at || {}, kids: kids.flat().filter((k) => k != null && k !== false && k !== '').map((k) => (typeof k === 'string' ? { x: k } : k)) }), T = (txt, tag = 'span', cls = '', at) => ({ tag, cls, at: at || {}, txt, kids: [] }), own = (sig, make) => ({ own: sig, make });
const same = (a, b) => a && b && a.own === b.own && ('x' in a) === ('x' in b) && a.tag === b.tag && ('txt' in a) === ('txt' in b) && (a.at.type || '') === (b.at.type || '');

export function createPaint(host, o = {}) {
  let tree = [], memo = new Map(), widths = new Map(), S = [], fast = false; const still = () => !!(o.motion && !o.motion()) || fast;
  /* ---------------- put it there, change it there */
  function grow(el, was, now) {
    if (still()) { el.textContent = now; return; } if (!now.startsWith(was)) { el.textContent = now; return; } const s = D.createElement('span'); s.className = 'nw'; s.textContent = now.slice(was.length); el.append(s);
    while (el.childNodes.length > 16) { const a = el.firstChild, b = a.nextSibling; if (a.nodeType === 3) { a.data += b.textContent; b.remove(); } else a.replaceWith(D.createTextNode(a.textContent)); }          // the words that have long arrived are plain text again
  }
  function make(v) {
    if (v.own !== undefined) { v.el = v.make(); return v.el; } if ('x' in v) { v.at = v.at || {}; v.el = D.createElement('span'); v.el.className = 'r-tx'; grow(v.el, '', v.x); return v.el; }
    const e = (v.el = D.createElement(v.tag)); if (v.cls) e.className = v.cls; for (const k in v.at) set(e, k, v.at[k]); if ('txt' in v) e.textContent = v.txt; else v.kids.forEach((k) => e.append(make(k))); if (v.on) v.on(e); return e;
  }
  const set = (e, k, x) => { if (x == null || x === false) e.removeAttribute(k); else if (k[0] === '-') e.style.setProperty(k, x); else e.setAttribute(k, x === true ? '' : x); };
  function patch(parent, was, now) {
    for (let i = 0; i < now.length; i++) {
      const a = was[i], b = now[i]; if (a === b) continue; if (!a) { parent.append(make(b)); continue; } if (!same({ at: {}, ...a }, { at: {}, ...b })) { a.el.replaceWith(make(b)); continue; } b.el = a.el; if (b.own !== undefined) continue;
      if ('x' in b) { if (a.x !== b.x) grow(b.el, a.x, b.x); continue; } if (a.cls !== b.cls) b.el.className = b.cls; for (const k in a.at) if (!(k in b.at)) set(b.el, k, null); for (const k in b.at) if (a.at[k] !== b.at[k]) set(b.el, k, b.at[k]);
      if ('txt' in b) { if (a.txt !== b.txt) b.el.textContent = b.txt; } else patch(b.el, a.kids, b.kids); if (b.fix) b.fix(b.el);
    } for (let i = now.length; i < was.length; i++) was[i].el.remove();
  }
  /* ---------------- what each part looks like */
  const STOP = /^[.,;:!?)%]+/, inl = (c) => c.map((x, i) => {
    if (typeof x === 'string') return { x: i && c[i - 1].t === 'math' ? x.replace(STOP, '') : x }; if (x.t === 'br') return h('br'); if (x.t === 'b') return h('strong', '', null, inl(x.c)); if (x.t === 'i') return h('em', '', null, inl(x.c)); if (x.t === 's') return h('s', '', null, inl(x.c)); if (x.t === 'code') return T(x.x, 'code', 'r-ic');
    if (x.t === 'a') return h('a', 'ln-a', { href: x.href, target: /^https/.test(x.href) ? '_blank' : null, rel: 'noopener noreferrer' }, inl(x.c)); if (x.t === 'cite') { const s = S[x.n - 1]; return s && s.url ? T(String(x.n), 'a', 'r-ct', { href: s.url, target: '_blank', rel: 'noopener noreferrer', title: s.title || '', 'aria-label': `Source ${x.n}: ${s.title || s.url}` }) : null; }
    if (x.t === 'math') return h('span', 'nb', null, own('m:' + x.x, () => { const s = D.createElement('span'); s.className = 'mx'; const m = mathml(x.x, false); if (m) s.append(m); else { s.className = 'r-ic'; s.textContent = x.x; } return s; }), T(((STOP.exec(typeof c[i + 1] === 'string' ? c[i + 1] : '') || [''])[0]))); if (x.t === 'img') return pic(x); return null;
  }).filter(Boolean);
  const pic = (x) => own('i:' + x.src, () => { const f = D.createElement('span'), i = D.createElement('img'); f.className = 'pc'; i.alt = x.alt || ''; i.decoding = 'async'; i.referrerPolicy = 'no-referrer'; i.onload = () => { f.classList.add('on'); if (o.onGrow) setTimeout(o.onGrow, 380); }; i.onerror = () => f.remove(); i.src = x.src; const w = D.createElement('span'); w.append(i); f.append(w); return f; });
  const copy = (text) => { const b = h('button', 'cb', { type: 'button' }, T('Copy')); b.on = (e) => e.addEventListener('click', () => { const t = e.__t, s = e.firstChild; const done = (ok) => { s.textContent = ok ? 'Copied' : 'Hold the words to copy'; e.dataset.ok = ok ? '1' : '0'; setTimeout(() => { s.textContent = 'Copy'; delete e.dataset.ok; }, 1700); }; try { navigator.clipboard.writeText(t).then(() => done(true), () => done(false)); } catch (_) { done(false); } }); b.fix = (e) => { e.__t = text; }; const on = b.on; b.on = (e) => { b.fix(e); on(e); }; return b; };
  const HEADC = "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; font-src data:; media-src data:; form-action 'none'; base-uri 'none'";
  const run = (text) => { const b = h('button', 'cb rn', { type: 'button', 'aria-expanded': 'false' }, T('Run')); b.on = (e) => e.addEventListener('click', () => { const box = e.closest('.cd'), f = box.querySelector('iframe'); if (f) { f.remove(); e.firstChild.textContent = 'Run'; e.setAttribute('aria-expanded', 'false'); } else { const n = D.createElement('iframe'); n.setAttribute('sandbox', 'allow-scripts'); n.referrerPolicy = 'no-referrer'; n.title = 'What the code makes'; n.srcdoc = `<!doctype html><meta http-equiv="Content-Security-Policy" content="${HEADC}"><meta name="viewport" content="width=device-width,initial-scale=1"><style>html{color-scheme:light;background:#fff}</style>${text}`; box.append(n); e.firstChild.textContent = 'Close'; e.setAttribute('aria-expanded', 'true'); } if (o.onGrow) o.onGrow(); }); return b; };
  const box = (b) => h('div', 'cd', { 'data-lang': b.lang }, h('div', 'cd-h', null, T(nameOf(b.lang)), !b.open && /^(?:html|svg)$/.test(b.lang) ? run(b.text) : null, !b.open ? copy(b.text) : null), h('pre', '', { tabindex: '0', 'aria-label': `${nameOf(b.lang)} code` }, h('code', '', null, lines(b.text, b.lang).map((l, i, A) => h('span', 'cl', null, l.map(([k, t]) => T(t, 'span', k ? 'k-' + k : '')), T(i < A.length - 1 ? '\n' : ''))))));
  function chart(b) {
    const c = chartOf(b.text, b.open); if (!c) return b.open ? h('div', 'cht') : box({ ...b, lang: 'text' }); const t = c.title ? T(c.title, 'p', 'ch-h') : null; if (c.type === 'line') return b.open ? h('div', 'cht wt') : h('div', 'cht', { role: 'img', 'aria-label': spoken(c) }, t, own('l:' + b.text, () => drawLine(c)));
    const sum = c.rows.reduce((a, r) => a + Math.max(0, r[1]), 0), pie = c.type === 'pie' && sum > 0, top = Math.max(...c.rows.map((r) => Math.abs(r[1])), 1e-9); return h('div', 'cht', { role: 'img', 'aria-label': spoken(c) }, t, c.rows.map((r) => h('div', 'ch-b', { 'data-neg': r[1] < 0, title: `${r[0]}: ${fmt(r[1], c.unit)}` }, T(r[0], 'span', 'r-n'), h('span', 'r-tr', null, h('i', '', { '--v': (Math.abs(r[1]) / (pie ? sum : top)).toFixed(4) })), T(pie ? `${Math.round(r[1] / sum * 100)}%` : fmt(r[1], c.unit), 'span', 'r-v'))));
  }
  const flow = (b) => { if (b.open) return h('div', 'cht wt'); const f = flowOf(b.text); return f ? h('div', 'cht', { role: 'img', 'aria-label': f.edges.map((e) => `${f.nodes.find((n) => n.id === e.a).t} to ${f.nodes.find((n) => n.id === e.b).t}${e.t ? ' (' + e.t + ')' : ''}`).join(', ') }, own('f:' + b.text, () => drawFlow(f))) : box({ ...b, lang: b.lang === 'flow' ? 'text' : b.lang }); };
  const NUM = /^[-+\u2212~]?\s?[$\u20ac\u00a3]?\d[\d,.]*\s?(?:%|[kKmMbB]n?|x|[a-zA-Z\u00b0/]{1,4})?$/, bare = (s) => String(s || '').replace(/[*_`]/g, '').trim();
  function table(b, key) {
    const W = b.head.length, R = b.raw; if (b.open && R.length < 2) return null; let w = widths.get(key); if (!w || w.length !== W) { w = b.hraw.map((x, i) => { const L = R.map((r) => bare(r[i]).length), m = Math.max(...L, 1), av = L.reduce((a, n) => a + n, 0) / (L.length || 1); const word = Math.max(...bare(x).split(/\s+/).concat(R.flatMap((r) => bare(r[i]).split(/\s+/))).map((y) => Math.min(y.length, 16))), head = Math.max(...bare(x).split(/\s+/).map((y) => y.length)); return Math.round(Math.max(word * 8.6, head * 9.2, Math.min(m, av * 1.5, 19) * 8) + 26); }); widths.set(key, w); }
    const sum = w.reduce((a, x) => a + x, 0), al = b.head.map((_, i) => { const a = b.al[i]; if (a) return a; const v = R.map((r) => bare(r[i])).filter(Boolean); return i && v.length && v.every((x) => NUM.test(x)) ? 'r' : ''; }), need = sum;
    return h('div', 'tw', { tabindex: '0', role: 'region', 'aria-label': 'Table' }, h('table', '', { '--mw': need + 'px' }, h('colgroup', '', null, w.map((x) => h('col', '', { style: `width:${(x / sum * 100).toFixed(2)}%` }))), h('thead', '', null, h('tr', '', null, b.head.map((c, i) => h('th', al[i], { scope: 'col' }, inl(c))))), h('tbody', '', null, b.rows.map((r) => h('tr', '', null, r.map((c, i) => h('td', al[i], null, inl(c))))))));
  }
  function block(b, key, lead) {
    switch (b.t) {
      case 'p': { const c = b.c; if (c.length === 1 && c[0].t === 'math') return block({ t: 'math', tex: c[0].x }, key); if (c.length && c.every((x) => x.t === 'img')) return h('div', 'pcs', null, c.map(pic)); return c.length ? h('p', lead ? 'ld' : '', null, inl(c)) : null; }
      case 'h': return b.c.length ? h(b.l === 2 ? 'h3' : 'h4', '', null, inl(b.c)) : null; case 'hr': return h('hr');
      case 'ul': case 'ol': return h(b.t, b.items.some((x) => x.tick != null) ? 'r-tk' : '', b.t === 'ol' && b.start > 1 ? { start: b.start, style: `counter-reset:li ${b.start - 1}` } : null, b.items.map((x, i) => h('li', '', x.tick != null ? { 'data-t': String(x.tick) } : null, x.c.map((y, k) => block(y, `${key}.${i}.${k}`)).filter(Boolean))));
      case 'quote': return h('blockquote', '', b.k ? { 'data-k': b.k } : null, b.c.map((x, i) => block(x, `${key}.${i}`)).filter(Boolean)); case 'math': return b.tex ? own('M:' + b.tex, () => { const d = D.createElement('div'); d.className = 'mb'; d.tabIndex = 0; const m = mathml(b.tex, true); if (m) d.append(m); else { const c = D.createElement('code'); c.className = 'r-ic'; c.textContent = b.tex; d.append(c); } return d; }) : null;
      case 'table': return table(b, key); case 'code': return b.lang === 'next' ? null : b.lang === 'chart' ? chart(b) : b.lang === 'flow' || b.lang === 'mermaid' && (b.open || flowOf(b.text)) ? flow(b) : box(b); default: return null;
    }
  }
  function draw(B, x = {}) {
    S = Array.isArray(x.sources) ? x.sources : S; fast = !!x.fast; const f = x.far && x.far[0], head = f && f.t === 'p' && textOf(f.c).length <= 190 && !f.c.some((y) => y.t === 'img'), N = [], keep = new Map();
    B.forEach((b, i) => { const k = `${i}|${b.t}|${b.open ? 1 : 0}|${S.length}|${i === 0 && head ? 1 : 0}|${b.src}`; let v = memo.get(k); if (v === undefined) v = block(b, String(i), i === 0 && head); keep.set(k, v); if (v) N.push(v); }); memo = keep; patch(host, tree, N); tree = N;
  }
  return { draw, clear() { tree = []; memo = new Map(); widths = new Map(); S = []; host.textContent = ''; } };
}
