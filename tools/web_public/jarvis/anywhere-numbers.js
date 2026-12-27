// JARVIS on every page, his eyes: finds the numbers standing on a page and says what each one is called there. Loaded by anywhere-point.js
// (tap a number) and anywhere-ask.js (what is on the screen). Reads only what the page shows; nothing is kept, sent or changed here.
//
//   parse(text)        -> [{ raw, i, n, unit, kind }]    kind: money | pct | r | times | clock | date | count | price
//   numbers(doc, opt)  -> [{ value, n, unit, kind, label, head, node, i, rect(), el }]   what can be seen now (opt.all: the whole page)
//   at(doc, x, y)      -> the number under the finger, or the nearest one within 26 px
//   name(node, raw, i) -> { label, head, line }           the words that belong to it: the table's heads, the caption beside it, its card's title
//   screen(doc)        -> { title, heads, shows }  what he is looking at right now
// Pure parts (parse, tidy) run in node. Test: tests/test_w26_j-anywhere.mjs, tests/jarvis_anywhere_point.cjs
const NUM = /(?:[+\-−–](?=\$?\d))?\$?\d[\d,]*(?:\.\d+)?(?::\d\d(?!\d))?(?:\s?(?:%|[kKMB]\b(?!\w)|R\b|x\b|×|bp\b|pts?\b|points?\b|pt\b|AM\b|PM\b|ET\b|min\b|h\b|d\b))*/g;
const MON = '(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\\.?', MONTH = new RegExp('\\b' + MON + ' $', 'i');
const DATE = new RegExp('(?:\\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*,? )?\\b' + MON + ' \\d{1,2}(?:,? 20\\d\\d)?(?!\\d|:\\d)|\\b20\\d\\d-\\d\\d(?:-\\d\\d)?(?!\\d)|\\b(?:(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun),? )?\\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\\b|\\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) \\d\\d?[-/]\\d\\d?(?![\\d:])', 'gi');
const SIZE = /^(?:25|50|100|150)K$/;                                    // 25K, 50K: the size in an account's name
export const one = (v, n) => { const s = String(v == null ? '' : v).replace(/[\u0000-\u001f\u200b-\u200f\u00a0]/g, ' ').replace(/\s+/g, ' ').trim(); return n && s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s; };

/** where a piece of text stands: its first line, when it runs over two */
export function rectOf(node, i, n) { const r = node.ownerDocument.createRange(); try { r.setStart(node, Math.min(i, node.data.length)); r.setEnd(node, Math.min(node.data.length, i + n)); } catch (_) { r.selectNodeContents(node); } const l = [...r.getClientRects()].filter((b) => b.width > 1); return l[0] || r.getBoundingClientRect(); }
/** every number in a piece of text, as written, with what kind it is */
export function parse(text) {
  const t0 = String(text || '').replace(/\u00a0/g, ' '), out = []; let m; NUM.lastIndex = DATE.lastIndex = 0;
  const t = t0.replace(DATE, (raw, i) => { out.push({ raw, i, n: NaN, unit: '', kind: 'date' }); return ' '.repeat(raw.length); });
  while ((m = NUM.exec(t))) {
    let raw = m[0].trim(), i = m.index; const before = t.slice(Math.max(0, i - 12), i), after = t.slice(i + m[0].length, i + m[0].length + 12);
    if (/[A-Za-z_]$/.test(before) || /^[A-Za-z_]/.test(after) && !/^(st|nd|rd|th)\b/.test(after)) continue;    // Q3, h1, 3D, NQ1: names, not numbers
    if (/^[–−-]/.test(raw) && /\d\s?$/.test(before)) { raw = raw.slice(1); i++; }                                 // 9:30-10:00, 2-4: a range, not a minus
    raw = raw.replace(/,$/, '');
    const neg = /^[-−–]/.test(raw), n0 = parseFloat(raw.replace(/[^\d.]/g, '')), big = /\d\s?k\b/i.test(raw) ? 1e3 : /\d\s?M\b/.test(raw) ? 1e6 : /\d\s?B\b/.test(raw) ? 1e9 : 1;
    if (!isFinite(n0)) continue;
    const kind = /\d:\d\d/.test(raw) || /[AP]M|ET$/.test(raw) ? 'clock' : /\$/.test(raw) ? 'money' : /%/.test(raw) ? 'pct' : /R$/.test(raw) ? 'r' : /[x×]$/.test(raw) ? 'times'
      : MONTH.test(before) || /^(19|20)\d\d$/.test(raw) || /^(st|nd|rd|th)\b/.test(after) ? 'date' : /^[\d,]{5,}(\.\d+)?$/.test(raw) && n0 > 9999 ? 'price' : 'count';
    if (SIZE.test(raw) || /#$/.test(before)) { out.push({ raw, i, n: n0 * big, unit: '', kind: 'name' }); continue; }
    const u = /(bp|pts?|points?|min|h|d)$/.exec(raw);
    out.push({ raw, i, n: (neg ? -1 : 1) * n0 * big, unit: u ? u[1] : kind === 'money' ? '$' : kind === 'pct' ? '%' : kind === 'r' ? 'R' : '', kind });
  }
  return out.sort((a, b) => a.i - b.i);
}
/** a caption without the numbers, arrows and marks around it */
export const tidy = (s, max) => { const t = one(s).replace(/^[\s·|:,;.()\-–−+/▲▼↑↓→●•]+|[\s·|:,;(\-–−+/▲▼↑↓→●•]+$/g, ''); const u = t && t === t.toUpperCase() && t.length > 5 ? t.toLowerCase().replace(/^[a-z]/, (x) => x.toUpperCase()).replace(/\b(\d+k|nq|es|pc|lit|atlas|vix|vxn|mffu|et|cpi|fed|pf|gdp|eod|us)\b/gi, (x) => x.toUpperCase()) : t; return one(u, max || 60); };

const SKIP = 'script,style,noscript,template,input,textarea,select,[hidden],[data-private-value],.tabbar,.oc-top,#jarvis-any';
const letters = (s) => /[a-z]{2}|\d[YMS]\b/i.test(String(s).replace(/\b(AM|PM|ET|min|pts?|bp)\b/g, ''));
const shown = (e, W) => { const c = W.getComputedStyle(e); return c.visibility !== 'hidden' && c.display !== 'none' && +c.opacity > .15; };
const isBlock = (e, W) => !/^(inline|contents)/.test(W.getComputedStyle(e).display);
function block(n, W) { let e = n.parentElement; while (e && e.parentElement && !isBlock(e, W)) e = e.parentElement; return e; }
export const sentence = (text, i) => { const t = String(text); let a = 0, b = t.length, m; const r = /[.!?](?=\s+[A-Z(])|\n/g; while ((m = r.exec(t))) { if (m.index < i) a = m.index + 1; else { b = m.index + 1; break; } } return one(t.slice(a, b), 220); };
const said = (e) => one(e.getAttribute('aria-label') || e.innerText || e.textContent || '');

/* the title of the card, the row or the part of the page it stands in */
const VAGUE = /^(every number|details?|numbers|more|all|at a glance)$/i;          // titles that name nothing
function headOf(e, not, doc, main) {
  for (let c = e, up = 0; c && c !== doc.body && up < 12; c = c.parentElement, up++) {
    /* one of several alike (a row, a tile): the words it starts with are its name */
    const pa = c.parentElement, alike = pa && c.tagName !== 'TD' && [...pa.children].filter((x) => x.tagName === c.tagName && (x.className === c.className || c.classList.length && x.classList.contains(c.classList[0]))).length > 1;
    if (alike && !c.matches('dt,dd,span,b,i,small,strong,em')) {
      const f = [...c.querySelectorAll('*')].find((x) => !x.children.length && !x.contains(e) && letters(x.textContent) && x.compareDocumentPosition(e) & 4 && x.getBoundingClientRect().height), t = f ? tidy(f.innerText || f.textContent, 60) : '';
      if (t && t.length < 34 && t !== not && !VAGUE.test(t)) return t;
    }
    /* else the last title before it in the smallest box that has one: never the title of the row above */
    const h = [...c.querySelectorAll('h1,h2,h3,h4,h5,legend,summary,[class*=title],[class*=name]')].filter((x) => !x.contains(e) && !x.closest(SKIP) && letters(x.textContent) && one(x.textContent).length < 64 && !VAGUE.test(one(x.textContent)) && x.compareDocumentPosition(e) & 4 && x.getBoundingClientRect().height && tidy(x.innerText || x.textContent, 48) !== not).pop();
    if (h) return tidy(h.innerText || h.textContent, 48);
  }
  return '';
}
/** the words that belong to this number on the page */
export function name(node, raw, at0) {
  const doc = node.ownerDocument, W = doc.defaultView, e = node.nodeType === 3 ? node.parentElement : node, main = doc.querySelector('main') || doc.body;
  const out = { label: '', head: '', line: '' }, B = block(node.nodeType === 3 ? node : e.firstChild || e, W) || e;
  out.head = headOf(e, '', doc, main); inner(); if (out.head && !out.prose && tidy(out.label).toLowerCase() === out.head.toLowerCase()) out.head = headOf(e, out.head, doc, main);
  return out;
  function inner() {
  /* a table: the head of the column, and the first cell of the row */
  const td = e.closest('td,th,[role=cell],[role=gridcell]'), tr = td && td.closest('tr,[role=row]');
  if (td && tr) {
    const cells = [...tr.children], k = cells.indexOf(td), tb = td.closest('table,[role=table],[role=grid]'), hr = tb && [...tb.querySelectorAll('tr,[role=row]')].find((x) => x !== tr && x.querySelector('th,[role=columnheader]') && x.children.length > k);
    const col = hr && k >= 0 ? tidy(said(hr.children[k]), 40) : '', row = k > 0 ? tidy(said(cells[0]), 40) : '';
    const cap = one(said(td).replace(raw, ' '), 80);
    out.label = [row, col && letters(col) ? col : letters(cap) ? tidy(cap, 40) : col].filter((x, i, a) => x && a.indexOf(x) === i).join(', ');
    out.line = one(cells.map((x) => said(x)).join(' · '), 200);
    if (letters(out.label)) return;
  }
  const dd = e.closest('dd'); if (dd) { let p = dd.previousElementSibling; while (p && p.tagName !== 'DT') p = p.previousElementSibling; if (p) { out.label = tidy(said(p), 60); out.line = one(said(dd), 200); return; } }
  /* inside running words: the sentence is its caption */
  const full = B.textContent, W2 = (s) => s.replace(DATE, ' ').replace(NUM, ' '), words = (W2(full).match(/[A-Za-z]{2,}/g) || []).length;
  if (words >= 4) {
    let i = at0 || 0; if (node.nodeType === 3) { const r = doc.createRange(); r.setStart(B, 0); try { r.setEnd(node, Math.min(at0 || 0, node.data.length)); i = r.toString().length; } catch (_) { /* the start */ } }
    out.line = sentence(full, i); const s = out.line;
    /* the nearest words: those before it, else those after it */
    const flat = one(full), want = one(full.slice(0, i) + '|').length - 1 - flat.indexOf(s.slice(0, 40)); let cut = -1; for (let k = s.indexOf(raw); k >= 0; k = s.indexOf(raw, k + 1)) if (cut < 0 || Math.abs(k - want) < Math.abs(cut - want)) cut = k;
    out.at = cut; const near = cut < 0 ? s : (tidy(s.slice(0, cut).split(' · ').pop().split(/[.;:,]\s|\(|\s[–-]\s/).filter(letters).pop() || '', 60) || tidy(s.slice(cut + raw.length).split(/[.;,)]\s| · /)[0] || '', 60));
    out.label = one(near || s, 60); out.prose = true; return;
  }
  /* a tile: the caption beside, above or under it. The smallest box round it that has words; of its captions the nearest one */
  const own = doc.createRange(); if (node.nodeType === 3) { own.selectNodeContents(node); } else own.selectNode(node);
  const r0 = own.getBoundingClientRect();
  for (let c = B, up = 0; c && up < 6 && c !== doc.body && c !== main; c = c.parentElement, up++) {
    const w = doc.createTreeWalker(c, 4), bits = []; let t, k = 0;
    while ((t = w.nextNode()) && k++ < 160) {
      const p = t.parentElement; if (!p || p.closest('script,style,[hidden],[aria-hidden=true]') && !p.contains(e)) continue;
      const txt = t === node ? t.data.slice(0, at0 || 0) + ' ' + t.data.slice((at0 || 0) + raw.length) : t.data;
      if (!letters(txt.replace(NUM, ' ')) || one(txt).length > 90) continue;
      const g = doc.createRange(); g.selectNodeContents(t); const r = g.getBoundingClientRect(); if (!r.width || !r.height || !shown(p, W)) continue;
      const dx = Math.max(0, r.left - r0.right, r0.left - r.right), dy = Math.max(0, r.top - r0.bottom, r0.top - r.bottom);
      const big = parseFloat(W.getComputedStyle(p).fontSize) > parseFloat(W.getComputedStyle(e).fontSize) * 1.2 ? 14 : 0;
      bits.push({ txt: tidy(txt.replace(/\s+/g, ' '), 60), d: (t === node ? 0 : dy * 1.3 + dx + big + (r.top >= r0.bottom - 2 ? 5 : 0) + (dy > 0 && dx > 0 ? 40 : 0) + (t !== node && /^\W{0,3}\d/.test(one(txt)) ? 90 : 0)), same: t === node });
    }
    const al = c.getAttribute('aria-label'); if (!bits.length && al && letters(al)) { out.label = tidy(al.replace(raw, ' '), 60); out.line = one(al, 200); break; }
    if (bits.length) { bits.sort((a, b) => a.d - b.d); const b0 = bits[0]; out.label = b0.same && bits[1] && b0.txt.length < 4 ? tidy(b0.txt + ' ' + bits[1].txt, 60) : b0.txt; out.line = one(said(c), 200); break; }
  }
  if (!out.label && out.head) { out.label = out.head; out.head = ''; }
  }
}
const full = (o) => { const l = o.label, h = o.head; return h && !o.prose && l && h.length < 34 && l.toLowerCase().indexOf(h.toLowerCase()) < 0 && h.toLowerCase().indexOf(l.toLowerCase()) < 0 ? `${h}: ${l}` : l || h; };
/* a step's number: it stands alone, and the row before it carries the number before it */
function ordinal(node, p) {
  if (one(node.data) !== p.raw) return false;
  for (let c = node.parentElement, up = 0; c && up < 4; c = c.parentElement, up++) {
    const b = p.n > 1 ? c.previousElementSibling : c.nextElementSibling; if (!b || b.tagName !== c.tagName) continue;
    const t = one(b.textContent), k = parseInt(t, 10); return k === (p.n > 1 ? p.n - 1 : 2) && /[a-z]/i.test(t);
  }
  return false;
}
function make(node, p) {
  const nm = name(node, p.raw, p.i);
  return { value: p.raw, n: p.n, unit: p.unit, kind: p.kind, label: nm.label, head: nm.head, line: nm.line, prose: !!nm.prose, at: nm.at, ord: p.kind === 'count' && p.n > 0 && p.n < 40 && ordinal(node, p), full: full(nm), node, i: p.i, el: node.parentElement,
    rect: () => rectOf(node, p.i, p.raw.length) };
}
/* a number split over several tags ("$" "401") is read as one piece: the text of its small line */
function texts(doc, seen, max) {
  const W = doc.defaultView, root = doc.body, w = doc.createTreeWalker(root, 4, { acceptNode: (t) => (/\d/.test(t.data) ? 1 : 3) }), out = []; let t, i = 0;
  while ((t = w.nextNode()) && i++ < 6000 && out.length < max) {
    const e = t.parentElement; if (!e || e.closest(SKIP)) continue;
    const r = doc.createRange(); r.selectNodeContents(t); const b = r.getBoundingClientRect();
    if (b.width < 3 || b.height < 6 || (seen && (b.bottom < 0 || b.top > W.innerHeight || b.right < 0 || b.left > W.innerWidth)) || !shown(e, W)) continue;
    out.push(t);
  }
  return out;
}
/** the marks only (cheap): where the numbers stand on the screen now */
export function marks(doc, max) { const o = []; for (const node of texts(doc, true, max || 160)) for (const p of parse(node.data)) o.push({ node, p }); return o; }
export function numbers(doc, opt) { const o = opt || {}, out = []; for (const t of texts(doc, !o.all, o.max || 200)) for (const p of parse(t.data)) out.push(make(t, p)); return out; }
export const read = (m) => make(m.node, m.p);
/** the number under the finger, or the nearest within 26 px */
export function at(doc, x, y, near) {
  let best = null, d0 = near == null ? 26 : near;
  for (const m of marks(doc, 400)) {
    const b = rectOf(m.node, m.p.i, m.p.raw.length), dx = Math.max(0, b.left - x, x - b.right), dy = Math.max(0, b.top - y, y - b.bottom), d = Math.hypot(dx, dy);
    if (d <= d0 && b.width && top(doc, m.node.parentElement, b)) { best = m; d0 = d - .01; }
  }
  return best && make(best.node, best.p);
}
/** is it really there and in front: not folded away, not cut off, not under a sheet or a bar? A clear layer over it (a link over a card) is fine */
export function top(doc, e, b) {
  const W = doc.defaultView, x = Math.min(Math.max(b.left + b.width / 2, 1), W.innerWidth - 1), y = Math.min(Math.max(b.top + b.height / 2, 1), W.innerHeight - 1), cx = b.left + b.width / 2, cy = b.top + b.height / 2;
  if (e.checkVisibility && !e.checkVisibility({ opacityProperty: true, visibilityProperty: true, contentVisibilityAuto: true })) return false;
  for (let a = e; a && a !== doc.body; a = a.parentElement) { if (W.getComputedStyle(a).overflow === 'visible') continue; const r = a.getBoundingClientRect(); if (cx < r.left || cx > r.right || cy < r.top || cy > r.bottom) return false; }
  const over = doc.elementsFromPoint(x, y).filter((z) => z.id !== 'jarvis-any'), kin = (n) => n === e || e.contains(n) || n.contains(e), ghost = !over.some((n) => n === e || e.contains(n));
  for (const n of over) { if (kin(n)) return true; const c = W.getComputedStyle(n), m = /rgba?\(([^)]+)\)/.exec(c.backgroundColor), al = m ? (m[1].split(',')[3] == null ? 1 : +m[1].split(',')[3]) : 0; if ((al > .5 || /^(IMG|VIDEO)$/.test(n.tagName)) && (!ghost || n.closest('[role=dialog],.tabbar,.hub-sheet'))) return false; }
  return true;
}
/** what is on the screen now: its part, its biggest numbers */
export function screen(doc, max) {
  const W = doc.defaultView, heads = [], list = numbers(doc, { max: 160 }).filter((x) => x.full && !/^(date|clock|name)$/.test(x.kind) && (!x.prose || parseFloat(W.getComputedStyle(x.el).fontSize) >= 24) && top(doc, x.el, x.rect()));
  doc.querySelectorAll('h1,h2,h3').forEach((h) => { const r = h.getBoundingClientRect(); if (r.height && r.bottom > 0 && r.top < W.innerHeight * .9 && shown(h, W) && !h.closest(SKIP) && letters(h.textContent)) { const t = tidy(h.innerText, 60); if (t && heads.indexOf(t) < 0) heads.push(t); } });
  const size = (x) => parseFloat(W.getComputedStyle(x.el).fontSize), seen = new Set();
  const shows = list.map((x) => ({ label: x.full, value: x.value, s: size(x) })).sort((a, b) => b.s - a.s).filter((x) => { const k = x.label + '|' + x.value; if (seen.has(k)) return false; seen.add(k); return true; }).slice(0, max || 8).map(({ label, value }) => ({ label, value }));
  return { heads: heads.slice(0, 6), shows };
}
/** is this number made up for practice? A "Sample city" mark counts for the whole page, a bare "Sample" only for the card it stands in */
export function sample(el) {
  const doc = el.ownerDocument, W = doc.defaultView, card = el.closest('section,article,[class*=card]');
  return [...doc.querySelectorAll('span,b,i,em,small,p,div,button')].some((n) => { if (n.children.length > 1 || n.textContent.length > 36) return false; const m = /^(sample|demo|practice|example)(?:\b.{0,14}\b(city|data|numbers|mode))?\.?$/i.exec(one(n.textContent)); return !!m && (!!m[2] || !!card && card.contains(n)) && n.getClientRects().length > 0 && shown(n, W); });
}
