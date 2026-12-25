/* ATLAS Research: the small kit the nine research pages share (lane a-pages). DOM builder (text is always text, never markup), data loader,
 * number words, a sharp canvas, pan / pinch / tap, the side sheet, sparklines, honest empty states. No page logic in here. */
const CSS = new URL('./pages.css', import.meta.url).href;
export function css() {
  if (document.querySelector('link[data-ap-css]')) return;
  const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = CSS; l.dataset.apCss = ''; document.head.append(l);
}
export function h(tag, attrs, ...kids) {
  const [name, ...cls] = tag.split('.'); const el = document.createElement(name || 'div');
  if (cls.length) el.className = cls.join(' ');
  if (attrs && (attrs.nodeType || typeof attrs !== 'object' || Array.isArray(attrs))) { kids.unshift(attrs); attrs = null; }
  for (const k in attrs || {}) {
    const v = attrs[k]; if (v == null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'style') { for (const p in v) p.startsWith('--') ? el.style.setProperty(p, v[p]) : (el.style[p] = v[p]); }
    else if (k === 'class') el.className += (el.className ? ' ' : '') + v;
    else if (k in el && typeof v === 'boolean') el[k] = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  add(el, kids); return el;
}
export function add(el, kids) { for (const k of kids) { if (k == null || k === false || k === '') continue; Array.isArray(k) ? add(el, k) : el.append(k.nodeType ? k : String(k)); } }
/** replace everything inside el; empty things are skipped, never printed as "null" */
export function fill(el, ...kids) { el.replaceChildren(); add(el, kids); return el; }
const NS = 'http://www.w3.org/2000/svg';
export function s(tag, attrs, ...kids) {
  const el = document.createElementNS(NS, tag); for (const k in attrs || {}) if (attrs[k] != null) k.startsWith('on') ? el.addEventListener(k.slice(2), attrs[k]) : el.setAttribute(k, attrs[k]);
  for (const k of kids.flat(9)) if (k != null) el.append(k.nodeType ? k : String(k)); return el;
}

/* ---- data: one fetch per file; the shell's store wins when it has the file ---- */
const cache = new Map();
export const DATA = new URL('../data/', import.meta.url).href;
export function load(name, ctx) {
  if (cache.has(name)) return cache.get(name);
  const p = (async () => {
    const st = ctx && ctx.store;
    for (const fn of ['data']) if (st && typeof st[fn] === 'function') { try { const v = await st[fn](name); if (v && typeof v === 'object') return v; } catch (e) { /* fall through to the file */ } break; }
    try { const r = await fetch(DATA + name + '.json'); return r.ok ? await r.json() : null; } catch (e) { return null; }
  })();
  cache.set(name, p); p.then(v => { if (!v) cache.delete(name); }); return p;
}
export const arr = v => Array.isArray(v) ? v : v && typeof v === 'object' ? Object.entries(v).map(([k, x]) => x && typeof x === 'object' && !Array.isArray(x) ? { id: k, ...x } : { id: k, value: x }) : [];
export const pick = (o, ...ks) => { for (const k of ks) if (o && o[k] != null && o[k] !== '') return o[k]; };
export const isNum = v => typeof v === 'number' && Number.isFinite(v);
/** anything (string, list, object) as plain text, never "[object Object]" */
export function words(v) {
  if (v == null) return ''; if (typeof v === 'string') return v; if (typeof v === 'boolean') return v ? 'yes' : 'no'; if (typeof v === 'number') return num(v);
  if (Array.isArray(v)) return v.map(words).filter(Boolean).join(' · ');
  const t = pick(v, 'text', 'label', 'title', 'name', 'q', 'why'); return t ? words(t) : Object.entries(v).map(([k, x]) => human(k) + ' ' + words(x)).join(' · ');
}
export const human = k => String(k).replace(/([a-z])([A-Z])/g, '$1 $2').replace(/[_-]+/g, ' ').trim();
export const cap = t => { t = String(t || ''); return t.charAt(0).toUpperCase() + t.slice(1); };

/* ---- numbers ---- */
export function num(v, d) { if (!isNum(v)) return '–'; const a = Math.abs(v); if (d == null) d = Number.isInteger(v) ? 0 : a >= 100 ? 0 : a >= 10 ? 1 : a >= 0.01 ? 2 : 4; return v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }).replace('-', '−'); }
export const signed = (v, d) => isNum(v) ? (v > 0 ? '+' : '') + num(v, d) : '–';
export const usd = v => isNum(v) ? (v < 0 ? '−$' : '$') + Math.abs(Math.round(v)).toLocaleString('en-US') : '–';
export const pval = p => !isNum(p) ? '–' : p < 0.001 ? '<0.001' : p.toFixed(3);
export const pct = (v, d = 0) => isNum(v) ? num(v * 100, d) + '%' : '–';
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], DOW = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
export function day(d, long) { const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(d || ''); if (!m) return d ? String(d) : '–'; const w = DOW[new Date(Date.UTC(+m[1], m[2] - 1, +m[3])).getUTCDay()]; return long ? `${w}, ${MON[m[2] - 1]} ${+m[3]}, ${m[1]}` : `${MON[m[2] - 1]} ${+m[3]}, ${m[1]}`; }
const NYF = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
export function ny(t) { const o = {}; for (const p of NYF.formatToParts(typeof t === 'number' ? t * (t < 1e12 ? 1000 : 1) : new Date(t))) o[p.type] = p.value; return { d: `${o.year}-${o.month}-${o.day}`, hm: `${o.hour}:${o.minute}`, m: +o.hour * 60 + +o.minute }; }
export function stamp(t) { if (!t) return ''; if (typeof t === 'string' && /^\d{4}-\d\d-\d\d$/.test(t)) return day(t); try { const n = ny(t); return n.d.includes('NaN') ? String(t) : `${day(n.d)}, ${n.hm} ET`; } catch (e) { return String(t); } }

/* ---- shared pieces ---- */
export const page = (id, title, line, ...right) => { css(); return h('section.ap', { class: 'ap-' + id, 'data-page': id }, h('header.ap-head', h('div', h('h1', title), line && h('p.ap-line', line)), right.length ? h('div.ap-tools', right) : null)); };
export const kind = (k) => h('span.ap-kind', { 'data-k': k }, k);
export const src = (...t) => h('p.ap-src', t);
export function empty(title, needs, extra) { return h('div.ap-empty', h('i.ap-empty-mark', { 'aria-hidden': 'true' }), h('h2', title), h('p', needs), extra || null); }
export function seg(items, cur, on, label) {
  const el = h('div.ap-seg', { role: 'group', 'aria-label': label || '' });
  const set = v => { for (const b of el.children) b.setAttribute('aria-pressed', String(b.dataset.v === String(v))); };
  for (const [v, t, n] of items) el.append(h('button', { type: 'button', 'data-v': v, onclick: () => { set(v); on(v); } }, t, n != null && h('span.n', num(n))));
  set(cur); el.set = set; return el;
}
export const search = (ph, on) => h('input.ap-search', { type: 'search', placeholder: ph, 'aria-label': ph, autocomplete: 'off', oninput: e => on(e.target.value.trim().toLowerCase()) });
export const stat = (l, v, sub, tone) => h('div.ap-stat', { 'data-tone': tone }, h('span', l), h('b', v), sub && h('small', sub));
/** what a status word means for the eye: tone + glyph; the word itself is always printed beside it */
export function tone(st) {
  const x = String(st || '').toLowerCase();
  if (/no measurable|no edge|faded/.test(x)) return 'mute';
  if (/did not hold|reject|fail|dead|refut|kill|broken/.test(x)) return 'bad';
  if (/degrad|inconcl|weak|warn|few|downgrad|unconfirmed|this test only/.test(x)) return 'warn';
  if (/support|promis|forward|holds|held|pass|surviv|confirmed/.test(x)) return 'good';
  if (/archiv|unexplored|no edge/.test(x)) return 'mute';
  return 'info';
}
export const status = st => h('span.ap-status', { 'data-tone': tone(st) }, cap(st || 'no status'));

/* side sheet: right on a computer, bottom on the phone. One at a time. */
let open = null;
export function sheet(title, body, onClose) {
  if (open) open(true); const back = document.activeElement;
  const wrap = h('div.ap-sheet', { role: 'dialog', 'aria-label': title }, h('div.ap-sheet-top', h('h2', title), h('button.ap-x', { type: 'button', 'aria-label': 'Close', onclick: () => close() }, '✕')), h('div.ap-sheet-body', body));
  const key = e => { if (e.key === 'Escape') { e.stopPropagation(); close(); } };
  let y0 = null; const top = wrap.firstChild;
  top.addEventListener('pointerdown', e => { if (e.target.closest('button')) return; y0 = e.clientY; top.setPointerCapture(e.pointerId); });
  top.addEventListener('pointermove', e => { if (y0 != null && innerWidth < 900) wrap.style.transform = `translateY(${Math.max(0, e.clientY - y0)}px)`; });
  const up = e => { if (y0 == null) return; const d = e.clientY - y0; y0 = null; wrap.style.transform = ''; if (d > 90 && innerWidth < 900) close(); };
  top.addEventListener('pointerup', up); top.addEventListener('pointercancel', up);
  function close(quiet) { if (open !== close) return; open = null; document.removeEventListener('keydown', key, true); wrap.remove(); if (onClose) onClose(); if (!quiet && back && back.isConnected) back.focus({ preventScroll: true }); }
  open = close; document.addEventListener('keydown', key, true); (document.querySelector('.ap') || document.body).append(wrap); wrap.querySelector('.ap-x').focus({ preventScroll: true }); return close;
}
export const closeSheet = () => { if (open) open(true); };

/* ---- canvas ---- */
export function colors(el) { const c = getComputedStyle(el), g = k => c.getPropertyValue(k).trim(); return { bg: g('--c-bg'), panel: g('--c-panel'), line: g('--c-line'), ink: g('--c-ink'), dim: g('--c-dim'), blue: g('--c-blue'), violet: g('--c-violet'), good: g('--c-good'), warn: g('--c-warn'), bad: g('--c-bad'), sans: g('--c-sans') || 'sans-serif', mono: g('--c-mono') || 'monospace' }; }
export function alpha(hex, a) { const m = /^#?([0-9a-f]{6})$/i.exec(hex); if (!m) return hex; const n = parseInt(m[1], 16); return `rgba(${n >> 16},${n >> 8 & 255},${n & 255},${a})`; }
/** canvas that stays sharp, redraws on size / theme change, one draw a frame */
export function board(el, draw, label) {
  const cv = h('canvas', { role: 'img', 'aria-label': label || '', tabindex: '0' }), g = cv.getContext('2d'); el.append(cv);
  let ok; const b = { cv, g, ready: new Promise(r => { ok = r; }), w: 0, h: 0, c: null, redraw, stop }; let raf = 0, dead = false;
  function size() { const r = el.getBoundingClientRect(), d = Math.min(3, devicePixelRatio || 1); b.w = r.width; b.h = r.height; cv.width = Math.round(r.width * d); cv.height = Math.round(r.height * d); cv.style.width = r.width + 'px'; cv.style.height = r.height + 'px'; b.d = d; b.c = colors(el); redraw(); if (b.w && b.h) ok(); }
  function redraw() { if (raf || dead) return; raf = requestAnimationFrame(() => { raf = 0; if (dead || !b.w || !b.h) return; if (!b.c.ink) b.c = colors(el); g.setTransform(b.d, 0, 0, b.d, 0, 0); g.clearRect(0, 0, b.w, b.h); draw(b, g, b.c); }); }
  const ro = new ResizeObserver(size), mo = new MutationObserver(() => { b.c = colors(el); redraw(); });
  ro.observe(el); mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme', 'data-scheme'] });
  const ln = document.querySelector('link[data-ap-css]'); if (ln && !ln.sheet) ln.addEventListener('load', size, { once: true });
  if (document.fonts) document.fonts.ready.then(redraw);
  function stop() { dead = true; cancelAnimationFrame(raf); ro.disconnect(); mo.disconnect(); }
  return b;
}
/** pan, pinch, wheel, tap over a board. view = {x,y,k}: screen = world * k + (x,y) */
export function panzoom(b, view, { min = 0.1, max = 6, tap, hover, drag } = {}) {
  const cv = b.cv, pts = new Map(); let moved = 0, d0 = 0, held = null, v = null; cv.style.touchAction = 'none';
  const at = e => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  const zoom = (f, x, y) => { const k = Math.max(min, Math.min(max, view.k * f)); f = k / view.k; view.x = x - (x - view.x) * f; view.y = y - (y - view.y) * f; view.k = k; b.redraw(); };
  cv.addEventListener('pointerdown', e => { try { cv.setPointerCapture(e.pointerId); } catch (x) { /* synthetic */ } const p = at(e); pts.set(e.pointerId, p); if (pts.size === 1) { moved = 0; v = null; held = drag ? drag.start(...p) : null; } else { held = null; const [a, c] = [...pts.values()]; d0 = Math.hypot(a[0] - c[0], a[1] - c[1]); moved = 99; } });
  cv.addEventListener('pointermove', e => {
    const p = at(e), o = pts.get(e.pointerId); if (!o) { if (hover && e.pointerType === 'mouse') hover(...p); return; }
    const dx = p[0] - o[0], dy = p[1] - o[1];
    if (pts.size === 1) { moved += Math.abs(dx) + Math.abs(dy); if (moved > 6) { held ? drag.move(held, ...p) : (view.x += dx, view.y += dy); b.redraw(); } pts.set(e.pointerId, p); }
    else if (pts.size === 2) { const was = [...pts.values()], mx0 = (was[0][0] + was[1][0]) / 2, my0 = (was[0][1] + was[1][1]) / 2; pts.set(e.pointerId, p); const [a, c] = [...pts.values()], d = Math.hypot(a[0] - c[0], a[1] - c[1]), mx = (a[0] + c[0]) / 2, my = (a[1] + c[1]) / 2; view.x += mx - mx0; view.y += my - my0; if (d0 > 0) zoom(d / d0, mx, my); d0 = d; }
  });
  const end = e => { const p = pts.get(e.pointerId); pts.delete(e.pointerId); if (held && drag.end) drag.end(held); held = null; if (p && !pts.size && moved <= 6 && e.type === 'pointerup' && tap) tap(...p); };
  cv.addEventListener('pointerup', end); cv.addEventListener('pointercancel', end);
  cv.addEventListener('wheel', e => { e.preventDefault(); const p = at(e); zoom(Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.0016)), ...p); }, { passive: false });
  cv.addEventListener('keydown', e => { const m = { ArrowLeft: [50, 0], ArrowRight: [-50, 0], ArrowUp: [0, 50], ArrowDown: [0, -50] }[e.key]; if (m) { view.x += m[0]; view.y += m[1]; b.redraw(); e.preventDefault(); } else if (e.key === '+' || e.key === '=') zoom(1.25, b.w / 2, b.h / 2); else if (e.key === '-') zoom(0.8, b.w / 2, b.h / 2); });
  return { zoom: f => zoom(f, b.w / 2, b.h / 2) };
}
export const still = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
export function glide(view, to, b, ms = 420) { if (still()) { Object.assign(view, to); b.redraw(); return; } const a = { ...view }, t0 = performance.now(), my = view.g = (view.g || 0) + 1; (function f(t) { if (view.g !== my) return; const u = Math.min(1, Math.max(0, (t - t0) / ms)), e = 1 - Math.pow(1 - u, 4); for (const k of ['x', 'y', 'k']) view[k] = a[k] + (to[k] - a[k]) * e; b.redraw(); if (u < 1) requestAnimationFrame(f); })(t0); }

/* ---- small svg charts ---- */
/** a line with a zero rule and a readout under the finger. pts: [y] or [[x,y]] */
export function line(pts, { hgt = 120, label = '', fmt = num, tone: tn, zero = true, xs } = {}) {
  const ys = (pts || []).map(p => Array.isArray(p) ? p[p.length - 1] : p && typeof p === 'object' ? pick(p, 'v', 'y', 'eq', 'usd') : p).filter(isNum); if (ys.length < 2) return h('p.ap-none', 'No curve saved for this one.');
  const lab = xs || (Array.isArray(pts[0]) ? pts.map(p => p[0]) : null), W = 600, lo = Math.min(...ys, zero ? 0 : Infinity), hi = Math.max(...ys, zero ? 0 : -Infinity), r = hi - lo || 1, X = i => i / (ys.length - 1) * W, Y = v => 6 + (1 - (v - lo) / r) * (hgt - 12);
  const d = ys.map((v, i) => (i ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(v).toFixed(1)).join(''), read = h('output', fmt(ys[ys.length - 1])), dot = s('line', { y1: 0, y2: hgt, class: 'cross', visibility: 'hidden' });
  const svg = s('svg', { viewBox: `0 0 ${W} ${hgt}`, preserveAspectRatio: 'none', role: 'img', 'aria-label': `${label}: from ${fmt(ys[0])} to ${fmt(ys[ys.length - 1])}, low ${fmt(Math.min(...ys))}, high ${fmt(Math.max(...ys))}`, style: `height:${hgt}px` }, zero && s('line', { x1: 0, x2: W, y1: Y(0), y2: Y(0), class: 'zero' }), s('path', { d, class: 'ln' }), dot);
  const mv = e => { const b = svg.getBoundingClientRect(), i = Math.max(0, Math.min(ys.length - 1, Math.round((e.clientX - b.left) / b.width * (ys.length - 1)))); dot.setAttribute('x1', X(i)); dot.setAttribute('x2', X(i)); dot.setAttribute('visibility', 'visible'); read.textContent = (lab ? words(lab[i]) + '  ' : `${i + 1} of ${ys.length}  `) + fmt(ys[i]); };
  svg.addEventListener('pointermove', mv); svg.addEventListener('pointerdown', mv); svg.addEventListener('pointerleave', () => { dot.setAttribute('visibility', 'hidden'); read.textContent = fmt(ys[ys.length - 1]); });
  return h('figure.ap-fig', { 'data-tone': tn || (ys[ys.length - 1] >= 0 ? 'good' : 'bad') }, h('figcaption', h('span', label), read), svg);
}
/** histogram: values -> bars; mark = a value to flag */
export function hist(vals, { bins = 21, hgt = 130, fmt = num, label = '', split = 0, marks = [] } = {}) {
  vals = vals.filter(isNum); if (vals.length < 3) return h('p.ap-none', 'Too few days to draw a distribution.');
  const so = [...vals].sort((a, b) => a - b); let lo = so[0], hi = so[so.length - 1]; const st = (hi - lo) / bins || 1, ct = Array(bins).fill(0); for (const v of vals) ct[Math.min(bins - 1, Math.floor((v - lo) / st))]++;
  const mx = Math.max(...ct), read = h('output', `${vals.length} days`), W = 600, w = W / bins;
  const svg = s('svg', { viewBox: `0 0 ${W} ${hgt}`, preserveAspectRatio: 'none', role: 'img', 'aria-label': `${label}: ${vals.length} days, middle ${fmt(so[so.length >> 1])}`, style: `height:${hgt}px` },
    ct.map((c, i) => { const mid = lo + (i + .5) * st, H = c / mx * (hgt - 8); return s('g', { onpointerenter: () => { read.textContent = `${c} day${c === 1 ? '' : 's'} between ${fmt(lo + i * st)} and ${fmt(lo + (i + 1) * st)}`; } }, s('rect', { x: i * w, y: 0, width: w, height: hgt, fill: 'transparent' }), c ? s('rect', { x: i * w + 1.5, y: hgt - H, width: w - 3, height: H, class: split != null ? (mid >= split ? 'up' : 'dn') : 'nb' }) : null); }),
    marks.map(m => isNum(m.v) && m.v >= lo && m.v <= hi ? s('line', { x1: (m.v - lo) / (hi - lo) * W, x2: (m.v - lo) / (hi - lo) * W, y1: 0, y2: hgt, class: 'mark' }) : null));
  svg.addEventListener('pointerleave', () => { read.textContent = `${vals.length} days`; });
  return h('figure.ap-fig.ap-hist', h('figcaption', h('span', label), read), svg, h('div.ap-ax', h('span', fmt(lo)), h('span', fmt(lo + (hi - lo) / 2)), h('span', fmt(hi))));
}
export const quant = (v, q) => { v = v.filter(isNum).sort((a, b) => a - b); if (!v.length) return NaN; const i = (v.length - 1) * q, a = Math.floor(i); return v[a] + (v[Math.min(a + 1, v.length - 1)] - v[a]) * (i - a); };
/** Wilson 95% range for a share */
export function wilson(k, n) { if (!n) return [NaN, NaN]; const z = 1.96, p = k / n, d = 1 + z * z / n, c = p + z * z / (2 * n), e = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return [(c - e) / d, (c + e) / d]; }

/** sessions.json {cols, rows} as columns; feature dictionary beside it */
export async function sessions(ctx) {
  const [S, F] = await Promise.all([load('sessions', ctx), load('features', ctx)]); if (!S || !Array.isArray(S.rows) || !S.rows.length) return null;
  const ix = {}; S.cols.forEach((c, i) => { ix[c] = i; }); const feats = arr(F && F.features), by = {}; feats.forEach(f => { by[f.id] = f; });
  const rows = S.rows, last = rows[rows.length - 1], di = ix.date ?? 0;
  return { cols: S.cols, rows, ix, feats, by, n: rows.length, at: S.at, get: (r, id) => (typeof r === 'number' ? rows[r] : r)[ix[id]], col: id => rows.map(r => r[ix[id]]), date: r => (typeof r === 'number' ? rows[r] : r)[di], find: d => rows.findIndex(r => r[di] === d), has: id => id in ix, last, first: S.cols.find.bind(S.cols), any: (...ids) => ids.find(i => i in ix), label: id => by[id] ? by[id].label || human(id) : human(id), knownAt: id => by[id] && by[id].knownAt };
}
export const hmm = t => { const m = /(\d\d?):(\d\d)/.exec(t || ''); return m ? +m[1] * 60 + +m[2] : null; };
