/* OBSIDIAN 2.0 small UI kit (PROJECT ASCEND 2026-12-09): text-only DOM helpers and two honest charts. No markup from data (textContent),
 * no libraries. Palette checked with the dataviz validator on #121518 (dark): money in #4aa85f (emerald, real), business costs #7a7d80
 * (violet), waiting drafts = the violet hatched. One $ axis, a legend, values only on the bars that have one, a tap / hover tooltip. */
const NS = 'http://www.w3.org/2000/svg';
export function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
function sv(tag, a, parent) { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); if (parent) parent.appendChild(e); return e; }
export const C = { inn: '#4aa85f', out: '#7a7d80' };
const short = (v) => (v >= 1000 ? `$${(v / 1000).toFixed(v >= 10000 ? 0 : 1)}k` : `$${Math.round(v)}`);

/** monthly bars: rows = [{label, inn, out, draft, tip: [lines]}]; host = a .chart div */
export function monthBars(host, rows, o) {
  const opt = o || {}; host.textContent = '';
  const W = opt.w || 340, H = opt.h || 150, padB = 20, padT = 14, n = rows.length || 1, gw = W / n, bw = Math.min(16, gw * 0.28);
  const max = Math.max(1, ...rows.map((r) => Math.max(r.inn || 0, (r.out || 0) + (r.draft || 0))));
  const svg = sv('svg', { viewBox: `0 0 ${W} ${H}`, role: 'group', 'aria-label': opt.label || 'Monthly money in and business costs' }, host);
  const defs = sv('defs', {}, svg), pat = sv('pattern', { id: 'ob2h' + (opt.id || ''), width: '4', height: '4', patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' }, defs);
  sv('rect', { width: '2', height: '4', fill: C.out }, pat);
  const y = (v) => H - padB - (v / max) * (H - padB - padT);
  sv('line', { x1: 0, x2: W, y1: H - padB + .5, y2: H - padB + .5, class: 'ax' }, svg);
  const tip = el('div', 'tip'); tip.hidden = true; host.appendChild(tip);
  rows.forEach((r, i) => {
    const cx = gw * i + gw / 2, x1 = cx - bw - 1, x2 = cx + 1;
    const bar = (x, v0, v1, fill, extra) => { if (!(v1 > v0)) return; const h = Math.max(2, y(v0) - y(v1)); sv('rect', { x, y: y(v1), width: bw, height: h, rx: Math.min(3, bw / 2), fill, ...(extra || {}) }, svg); };
    bar(x1, 0, r.inn || 0, C.inn);
    bar(x2, 0, r.out || 0, C.out);
    if (r.draft) bar(x2, r.out || 0, (r.out || 0) + r.draft, `url(#ob2h${opt.id || ''})`, { stroke: C.out, 'stroke-width': '1' });
    if (r.inn) sv('text', { x: x1 + bw / 2, y: y(r.inn) - 4, 'text-anchor': 'middle', class: 'vl' }, svg).textContent = short(r.inn);
    const tot = (r.out || 0) + (r.draft || 0); if (tot) sv('text', { x: x2 + bw / 2, y: y(tot) - 4, 'text-anchor': 'middle', class: 'vl' }, svg).textContent = short(tot);
    sv('text', { x: cx, y: H - 5, 'text-anchor': 'middle', class: 'axl' }, svg).textContent = r.label;
    const hit = sv('rect', { x: gw * i, y: 0, width: gw, height: H, class: 'hit', tabindex: '0', role: 'button', 'aria-label': (r.tip || []).join('. ') }, svg);
    const show = () => { tip.textContent = ''; (r.tip || []).forEach((l, k) => { const d = el('div', k ? '' : 't-small', l); if (!k) d.style.fontWeight = '600'; tip.appendChild(d); });
      const bb = host.getBoundingClientRect(), sx = bb.width / W; tip.style.left = Math.max(70, Math.min(bb.width - 70, cx * sx)) + 'px'; tip.style.top = Math.max(0, y(Math.max(r.inn || 0, tot)) * sx - 6) + 'px'; tip.hidden = false; };
    hit.addEventListener('mouseenter', show); hit.addEventListener('focus', show); hit.addEventListener('click', show);
    hit.addEventListener('mouseleave', () => { tip.hidden = true; }); hit.addEventListener('blur', () => { tip.hidden = true; });
  });
  return svg;
}

/** a legend row: items = [[color or 'hatch', label]] */
export function legend(host, items) {
  host.textContent = ''; items.forEach(([c, t]) => { const s = el('span'), i = el('i', c === 'hatch' ? 'hatch' : ''); if (c !== 'hatch') i.style.background = c; s.appendChild(i); s.appendChild(document.createTextNode(t)); host.appendChild(s); });
}

/** horizontal bars (one series, so no legend): items = [{name, v, text}] scaled to the largest */
export function hbars(host, items) {
  host.textContent = ''; const max = Math.max(1, ...items.map((x) => Math.abs(x.v || 0)));
  items.forEach((x) => { const r = el('div', 'hbar'); r.appendChild(el('span', '', x.name)); r.appendChild(el('span', 'v', x.text)); const b = el('div', 'bar'), i = el('i'); i.style.width = Math.max(2, Math.round(Math.abs(x.v || 0) / max * 100)) + '%'; b.appendChild(i); r.appendChild(b); host.appendChild(r); });
}

/** a feed row: { dept, status, title, sub, right, rightUp, href } */
export function row(x) {
  const r = el(x.href ? 'a' : 'div', 'rw'); if (x.href) r.href = x.href;
  r.appendChild(el('span', 'dt ' + (x.status === 'problem' ? 'problem' : x.dept || '')));
  const t = el('span', 'tx'); t.appendChild(el('b', '', x.title)); if (x.sub) t.appendChild(el('span', '', x.sub)); r.appendChild(t);
  if (x.right) { const v = el('span', 'vv' + (x.rightUp ? ' up' : '')); if (x.mark) v.appendChild(el('i', 'mk ' + x.mark)); v.appendChild(document.createTextNode(x.right)); r.appendChild(v); }
  return r;
}
export function list(host, items, draw, empty) {
  host.textContent = ''; if (!items.length) { host.appendChild(el('p', 'empty2', empty)); return; } items.forEach((x) => host.appendChild(draw(x)));
}

/** one series of bars (real business income) with a dashed reference line (what you need); the line is labeled on the chart */
export function barsWithLine(host, rows, line, o) {
  const opt = o || {}; host.textContent = '';
  const W = 340, H = 130, padB = 20, padT = 16, n = rows.length || 1, gw = W / n, bw = Math.min(22, gw * 0.45);
  const max = Math.max(1, line || 0, ...rows.map((r) => r.v || 0)) * 1.08;
  const svg = sv('svg', { viewBox: `0 0 ${W} ${H}`, role: 'group', 'aria-label': opt.label || '' }, host);
  const y = (v) => H - padB - (v / max) * (H - padB - padT);
  sv('line', { x1: 0, x2: W, y1: H - padB + .5, y2: H - padB + .5, class: 'ax' }, svg);
  const tip = el('div', 'tip'); tip.hidden = true; host.appendChild(tip);
  rows.forEach((r, i) => {
    const cx = gw * i + gw / 2;
    if (r.v > 0) { sv('rect', { x: cx - bw / 2, y: y(r.v), width: bw, height: Math.max(2, y(0) - y(r.v)), rx: 3, fill: C.inn }, svg); sv('text', { x: cx, y: y(r.v) - 4, 'text-anchor': 'middle', class: 'vl' }, svg).textContent = short(r.v); }
    else sv('rect', { x: cx - bw / 2, y: y(0) - 2, width: bw, height: 2, rx: 1, fill: 'rgba(158,161,164,.35)' }, svg);
    sv('text', { x: cx, y: H - 5, 'text-anchor': 'middle', class: 'axl' }, svg).textContent = r.label;
    const hit = sv('rect', { x: gw * i, y: 0, width: gw, height: H, class: 'hit', tabindex: '0', role: 'button', 'aria-label': `${r.label}: ${r.text}` }, svg);
    const show = () => { tip.textContent = `${r.label}: ${r.text}`; const bb = host.getBoundingClientRect(), sx = bb.width / W; tip.style.left = Math.max(70, Math.min(bb.width - 70, cx * sx)) + 'px'; tip.style.top = Math.max(0, y(r.v || 0) * sx - 6) + 'px'; tip.hidden = false; };
    hit.addEventListener('mouseenter', show); hit.addEventListener('focus', show); hit.addEventListener('click', show);
    hit.addEventListener('mouseleave', () => { tip.hidden = true; }); hit.addEventListener('blur', () => { tip.hidden = true; });
  });
  if (line > 0) {
    sv('line', { x1: 0, x2: W, y1: y(line), y2: y(line), stroke: '#af47f5', 'stroke-width': '1.5', 'stroke-dasharray': '4 4' }, svg);
    sv('text', { x: W - 2, y: y(line) - 5, 'text-anchor': 'end', class: 'vl', style: 'fill:#af47f5' }, svg).textContent = opt.lineLabel || short(line);
  }
  return svg;
}
