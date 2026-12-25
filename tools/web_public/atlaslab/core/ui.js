// ATLAS Research: small building blocks every page shares. Text from files always goes in as text, never as markup.
//   h('div.panel', {onclick}, 'text', child, [children])      an element ('tag.class.class#id')
//   panel('Title', {note, more:[label, hash], id}, ...body)   the standard panel (header row + body)
//   stat(label, value, {unit, tone, note})  ·  tag(text, tone)  ·  waiting(title, line)  ·  table(cols, rows, {onRow})  ·  spark([numbers], {w,h,tone})
//   fmt.num / pct / signed / usd / pts / ago / date / time / when      tone: up | down | warn | ai | accent | mute
export function h(sel, ...kids) {
  const m = /^([a-z0-9]+)?(.*)$/i.exec(sel), svg = /^(svg|path|g|line|rect|circle|polyline|text|title)$/.test(m[1] || '');
  const el = svg ? document.createElementNS('http://www.w3.org/2000/svg', m[1]) : document.createElement(m[1] || 'div');
  (m[2].match(/[.#][\w-]+/g) || []).forEach((x) => (x[0] === '.' ? el.classList.add(x.slice(1)) : (el.id = x.slice(1))));
  if (kids.length && kids[0] && typeof kids[0] === 'object' && !Array.isArray(kids[0]) && !(kids[0] instanceof Node)) {
    const at = kids.shift();
    for (const k in at) { const x = at[k]; if (x == null || x === false) continue; if (k.slice(0, 2) === 'on') el.addEventListener(k.slice(2), x); else if (k === 'style' && typeof x === 'object') for (const s in x) el.style.setProperty(s, x[s]); else el.setAttribute(k, x === true ? '' : x); }
  }
  add(el, kids); return el;
}
export function add(el, kids) { [].concat(kids).flat(9).forEach((k) => { if (k != null && k !== false) el.append(k instanceof Node ? k : String(k)); }); return el; }
export function fill(el, ...kids) { el.replaceChildren(); return add(el, kids); }

const NY = 'America/New_York', isNum = (x) => typeof x === 'number' && Number.isFinite(x);
const D = (o) => { const f = new Intl.DateTimeFormat('en-US', o); return (d) => f.format(d); };
const dShort = D({ timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' }), dFull = D({ timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' });
const dStamp = D({ timeZone: NY, month: 'short', day: 'numeric' }), dClock = D({ timeZone: NY, hour: 'numeric', minute: '2-digit' });
/** any time a file may carry -> milliseconds: unix s / ms, ISO, or '2026-12-25 18:42 ET' (New York wall time) */
export function toMs(x) {
  if (isNum(x)) return x < 1e12 ? x * 1000 : x;
  const m = /^(\d{4}-\d\d-\d\d)[ T](\d\d:\d\d)(:\d\d)?(?:\.\d+)?\s*(ET|EST|EDT|America\/New_York)?$/.exec(String(x || '').trim());
  if (!m) return Date.parse(x); const u = Date.parse(m[1] + 'T' + m[2] + (m[3] || ':00') + 'Z');
  const w = new Date(u + 5 * 36e5).toLocaleString('en-US', { timeZone: NY, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' }), q = /(\d+)\/(\d+)\/(\d+), (\d+):(\d+):(\d+)/.exec(w);
  return u + 5 * 36e5 + (u - Date.UTC(q[3], q[1] - 1, q[2], q[4] % 24, q[5], q[6]));
}
const ms = toMs;
export const fmt = {
  num: (x, d = 0) => (isNum(x) ? x.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }).replace('-', '\u2212') : '\u2013'),
  signed: (x, d = 0) => (isNum(x) ? (x > 0 ? '+' : '') + fmt.num(x, d) : '\u2013'),
  pct: (x, d = 0) => (isNum(x) ? fmt.num(x * 100, d) + '%' : '\u2013'),           // 0.42 -> 42%
  pts: (x, d = 0) => (isNum(x) ? fmt.num(x, d) + ' pts' : '\u2013'),
  usd: (x) => (isNum(x) ? (x < 0 ? '\u2212$' : '$') + Math.abs(Math.round(x)).toLocaleString('en-US') : '\u2013'),
  p: (x) => (isNum(x) ? (x < 0.001 ? '< 0.001' : x.toFixed(3)) : '\u2013'),
  date: (d, long) => { const t = Date.parse(String(d).slice(0, 10) + 'T12:00:00Z'); return Number.isFinite(t) ? (long ? dFull : dShort)(new Date(t)) : String(d || '\u2013'); },
  time: (x) => { const t = ms(x); return Number.isFinite(t) ? dClock(new Date(t)) + ' ET' : '\u2013'; },
  when: (x) => { const t = ms(x); return Number.isFinite(t) ? dStamp(new Date(t)) + ', ' + dClock(new Date(t)) + ' ET' : '\u2013'; },
  ago: (x) => { const t = ms(x); if (!Number.isFinite(t)) return '\u2013'; const s = Math.max(0, (Date.now() - t) / 1000), u = (n, w) => n + ' ' + w + (n === 1 ? '' : 's') + ' ago'; return s < 90 ? 'just now' : s < 5400 ? u(Math.round(s / 60), 'minute') : s < 129600 ? u(Math.round(s / 3600), 'hour') : u(Math.round(s / 86400), 'day'); },
};

const ICON = {
  command: 'M3 4h7v9H3zM14 4h7v5h-7zM14 13h7v7h-7zM3 17h7v3H3z', lab: 'M9 3h6M10 3v6l-5.5 9.2A2 2 0 0 0 6.2 21h11.6a2 2 0 0 0 1.7-2.8L14 9V3M7.5 15h9', library: 'M4 4h4v16H4zM10 4h4v16h-4zM16.2 5.2l3.4-.8 2.4 15-3.6.6z',
  evolution: 'M6 4a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM6 16a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM18 10a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM6 8v8M8 6c5 0 3 6 8 6M8 18c5 0 3-6 8-6', market: 'M3 17l5-6 4 3 8-9M15 5h5v5M3 21h18', memory: 'M12 3a9 9 0 1 0 9 9M12 7v5l3.5 2M21 4v5h-5',
  replay: 'M11 6l-8 6 8 6zM21 6l-8 6 8 6z', unknown: 'M9 9a3 3 0 1 1 4.2 2.8c-.8.4-1.2 1-1.2 1.9v.6M12 18h.01M12 2.8a9.2 9.2 0 1 0 0 18.4 9.2 9.2 0 0 0 0-18.4z', skeptic: 'M12 3l8 3v6c0 4.6-3.3 7.9-8 9-4.7-1.1-8-4.4-8-9V6zM9.5 9.5l5 5M14.5 9.5l-5 5',
  graph: 'M5 7a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM19 9a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM9 21a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM18 20a1.6 1.6 0 1 0 0-3.2 1.6 1.6 0 0 0 0 3.2zM7 5.4l10 1.2M5.7 7l2.7 10M17.6 8.8L10.3 17.4M18.8 9l-.6 7.8', journal: 'M6 3h12v18H6zM9 3v18M12 8h3M12 12h3',
  inbox: 'M3 13l3-8h12l3 8v6H3zM3 13h5l1.5 3h5L16 13h5', analyst: 'M4 5h16v11H11l-5 4v-4H4zM8 9h8M8 12h5', datacenter: 'M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3',
  settings: 'M4 7h9M17 7h3M4 17h3M11 17h9M15 4.8v4.4M9 14.8v4.4', menu: 'M4 7h16M4 12h16M4 17h16', close: 'M6 6l12 12M18 6L6 18', search: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM16.2 16.2L21 21', send: 'M5 12h13M12.5 6l6 6-6 6', back: 'M14 6l-6 6 6 6', right: 'M10 6l6 6-6 6',
  expand: 'M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5', side: 'M4 4h16v16H4zM9.5 4v16', plus: 'M12 5v14M5 12h14', play: 'M7 5l12 7-12 7z', check: 'M5 12.5l4.5 4.5L19 7.5',
};
export function icon(name, size = 18) { const s = h('svg', { viewBox: '0 0 24 24', width: size, height: size, fill: 'none', stroke: 'currentColor', 'stroke-width': 1.6, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true' }, h('path', { d: ICON[name] || ICON.unknown })); s.classList.add('ic'); return s; }

export const tag = (t, tone) => h('span.tag' + (tone ? '.t-' + tone : ''), t);
export const dot = (tone) => h('i.dot' + (tone ? '.t-' + tone : ''), { 'aria-hidden': 'true' });
export function stat(label, value, o = {}) { return h('div.stat', h('span.stat-k', label), h('span.stat-v.num' + (o.tone ? '.t-' + o.tone : ''), value, o.unit ? h('small', ' ' + o.unit) : null), o.note ? h('span.stat-n', o.note) : null); }
export function panel(title, o, ...body) {
  if (typeof o !== 'object' || o == null || o instanceof Node || Array.isArray(o)) { body.unshift(o); o = {}; }
  return h('section.panel' + (o.cls ? '.' + o.cls : ''), { id: o.id, 'aria-label': title }, h('header.panel-h', h('h2', title), o.note ? h('span.panel-n', o.note) : null, o.tools || null, o.more ? h('a.panel-m', { href: o.more[1] }, o.more[0], icon('right', 14)) : null), h('div.panel-b', body));
}
export const waiting = (title, line, more) => h('div.wait', h('i.wait-l', { 'aria-hidden': 'true' }), h('strong', title), line ? h('p', line) : null, more || null);
/** cols: [{k:'key'|fn, t:'Title', num:true, w:'120px', hide:true (hidden on a phone)}] */
export function table(cols, rows, o = {}) {
  const val = (c, r) => (typeof c.k === 'function' ? c.k(r) : r[c.k]), cls = (c) => (c.num ? '.r.num' : '') + (c.hide ? '.wide' : '');
  return h('div.tbl', h('table', o.caption ? h('caption', o.caption) : null, h('thead', h('tr', cols.map((c) => h('th' + (c.num ? '.r' : '') + (c.hide ? '.wide' : ''), { style: c.w ? { width: c.w } : null, scope: 'col' }, c.t)))),
    h('tbody', rows.map((r) => { const go = o.onRow && (() => o.onRow(r)); return h('tr' + (go ? '.go' : ''), go ? { onclick: go, tabindex: 0, onkeydown: (e) => { if (e.key === 'Enter') go(); } } : {}, cols.map((c) => h('td' + cls(c), val(c, r)))); }))));
}
/** a small line drawn from real numbers; fewer than 2 = nothing */
export function spark(a, o = {}) {
  const v = (a || []).filter(isNum); if (v.length < 2) return h('span.mute', '\u2013');
  const w = o.w || 96, ht = o.h || 26, lo = Math.min(...v, o.zero ? 0 : Infinity), hi = Math.max(...v, o.zero ? 0 : -Infinity), sp = hi - lo || 1, X = (i) => (i / (v.length - 1)) * (w - 2) + 1, Y = (x) => ht - 2 - ((x - lo) / sp) * (ht - 4);
  const s = h('svg', { viewBox: `0 0 ${w} ${ht}`, width: w, height: ht, role: 'img', 'aria-label': o.label || 'line' });
  s.classList.add('spark', 't-' + (o.tone || (v[v.length - 1] >= v[0] ? 'up' : 'down')));
  if (o.zero) s.append(h('line', { x1: 0, x2: w, y1: Y(0), y2: Y(0), stroke: 'var(--line2)', 'stroke-width': 1 }));
  s.append(h('polyline', { points: v.map((x, i) => X(i).toFixed(1) + ',' + Y(x).toFixed(1)).join(' '), fill: 'none', stroke: 'currentColor', 'stroke-width': 1.5, 'stroke-linejoin': 'round' }));
  return s;
}
/** how a strategy's status or an experiment's verdict is coloured, the same on every page */
export const TONE = { 'holds up': 'up', supported: 'up', 'out-of-sample supported': 'up', promising: 'accent', 'forward testing': 'accent', 'under review': 'warn', weak: 'warn', degrading: 'warn', inconclusive: 'mute', 'too few': 'mute', 'no edge': 'mute', rejected: 'down', hypothesis: 'ai', researching: 'ai', backtesting: 'ai', unexplored: 'mute', archived: 'mute' };
export const verdict = (t) => tag(t || 'unrated', TONE[String(t || '').toLowerCase()] || 'mute');
/** what the engine is really doing. status.json is written when the engine runs; an old 'running' is not running */
export function engineState(s) {
  if (!s) return { tone: 'mute', name: 'Not connected', line: 'No status file from the research engine yet.' };
  const L = s.lastRun, t = toMs((L && (L.end || L.at)) || (typeof L === 'string' && L) || s.at || ''), age = (Date.now() - t) / 60000, st = String(s.state || '').toLowerCase();
  if (/error|fail/.test(st)) return { tone: 'down', name: 'Error', line: 'The last run ended with an error, ' + fmt.ago(t) + '.' };
  if (/pause/.test(st)) return { tone: 'warn', name: 'Paused', line: 'Paused ' + fmt.ago(t) + '.' };
  if (/wait/.test(st)) return { tone: 'warn', name: 'Waiting for data', line: 'Waiting since ' + fmt.when(t) + '.' };
  if (/run|work|active/.test(st) && (Date.now() - toMs(s.at || '')) / 60000 < 15) return { tone: 'up', name: 'Running', line: 'Running now, heard ' + fmt.ago(s.at) + '.' };
  return { tone: age > 72 * 60 ? 'warn' : 'accent', name: 'Idle', line: Number.isFinite(t) ? 'Last run ' + fmt.ago(t) + '. It runs in bursts, not all the time.' : 'No run recorded yet.' };
}
/** how many ideas are left after each hurdle: [{k, n}] */
export function funnel(f) {
  if (!Array.isArray(f) || f.length < 2 || !isNum(f[0].n) || !f[0].n) return null; const m = Math.log(f[0].n + 1);
  return h('ol.funnel', { 'aria-label': 'How many ideas are left after each hurdle' }, f.map((x, i) => h('li', h('span', x.k[0].toUpperCase() + x.k.slice(1)), h('i', { style: { width: Math.max(x.n ? 1.5 : 0, (Math.log(x.n + 1) / m) * 100) + '%' } }), h('b.num' + (i === f.length - 1 ? '.t-' + (x.n ? 'up' : 'warn') : ''), fmt.num(x.n)))));
}
export default { funnel, engineState, toMs, h, add, fill, fmt, icon, tag, dot, stat, panel, waiting, table, spark, verdict, TONE };
