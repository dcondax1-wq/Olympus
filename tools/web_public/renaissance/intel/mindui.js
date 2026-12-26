// The screens' small parts for the mind hubs (lane d-mind, 2026-12-25): DOM helpers, evidence lines, tiny charts, the ask bar, workspaces.
// Text goes in by textContent only. The style sheet is added once, from here.
import { P, F, gather, daily, arr, num, plural, usd, hours, src, mine, connections, linkWords, LEVEL } from './mind.js';
import * as J from './judge.js';
import * as B from './briefs.js';
import * as A from './ask.js';

export const h = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; for (const k of kids.flat()) if (k != null && k !== false) e.append(k.nodeType ? k : document.createTextNode(String(k))); return e; };
const NS = 'http://www.w3.org/2000/svg';
export const s = (tag, at, ...kids) => { const e = document.createElementNS(NS, tag); for (const k in at || {}) if (at[k] != null) e.setAttribute(k, at[k]); for (const k of kids) if (k != null) e.append(k.nodeType ? k : document.createTextNode(String(k))); return e; };
export const clear = (e) => { while (e.firstChild) e.removeChild(e.firstChild); return e; };
export function css() { if (document.getElementById('miCss')) return; const l = document.createElement('link'); l.id = 'miCss'; l.rel = 'stylesheet'; l.href = new URL('./mind.css?v=1', import.meta.url).href; document.head.append(l); }
const okHref = (u) => (typeof u === 'string' && u && !/^\s*(javascript|data|vbscript):/i.test(u) ? u : '');
const ageOf = (at) => { if (!at) return ''; const m = (Date.now() - at) / 6e4; return m < 0 ? '' : m < 60 ? `${Math.max(1, Math.round(m))} min old` : m < 2880 ? `${Math.round(m / 60)} h old` : `${Math.round(m / 1440)} days old`; };
export function link(label, href, cls) { const u = okHref(href), a = h(u ? 'a' : 'span', cls || 'mi-link', label); if (u) a.href = u; return a; }
export function evidence(list) { const b = h('div', 'mi-ev'); for (const e of arr(list)) { const t = [e.label, e.value, ageOf(e.at)].filter(Boolean).join(' · '); b.append(okHref(e.href) ? link(t, e.href, 'x') : h('span', '', t)); } return b; }
export const kv = (rows, cls) => h('dl', 'mi-kv ' + (cls || ''), rows.filter((r) => r && r[1]).map(([k, v]) => h('div', '', h('dt', '', k), h('dd', '', v))));
export const lead = (t, sub) => h('header', '', h('h2', 'mi-lead', t), sub ? h('p', 'mi-sub', sub) : null);
export const head = (t, sub) => [h('h2', 'mi-h', t), sub ? h('p', 'mi-sub', sub) : null].filter(Boolean);
export const itemLine = (x) => { const u = okHref(x.href), e = h(u ? 'a' : 'div', 'mi-row', h('span', 'mi-t' + (x.tone === 'bad' ? ' mi-bad' : x.tone === 'good' ? ' mi-good' : ''), x.text), x.sub ? h('span', 'mi-s', String(x.sub).replace(/^[a-z](?=[a-z]* )/, (c) => c.toUpperCase())) : null); if (u) e.href = u; e.querySelector('.mi-t').style.fontSize = '16px'; return e; };
export async function world(core) { css(); const W = await gather({ core }); W.prefs = B.mindPrefs(); W.briefPrefs = B.loadPrefs(); return W; }

/** a row of tabs: [[id, name]] */
export function tabs(list, on, pick) {
  const box = h('div', 'mi-tabs'); box.setAttribute('role', 'tablist');
  for (const [id, n] of list) { const b = h('button', '', n); b.type = 'button'; b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', String(id === on)); b.addEventListener('click', () => { for (const x of box.children) x.setAttribute('aria-selected', String(x === b)); pick(id); }); box.append(b); } return box;
}

/* ------------------------------------------------------------------ tiny charts: one series, no axis noise, named for a screen reader */
export function spark(v, label) { const n = v.length; if (n < 2) return null; const lo = Math.min(...v, 0), hi = Math.max(...v, lo + 1e-9), x = (i) => 3 + (i / (n - 1)) * 78, y = (q) => 31 - ((q - lo) / (hi - lo)) * 28; return s('svg', { viewBox: '0 0 84 34', role: 'img', 'aria-label': label || 'The last days' }, s('polyline', { points: v.map((q, i) => `${x(i).toFixed(1)},${y(q).toFixed(1)}`).join(' ') }), s('circle', { cx: x(n - 1), cy: y(v[n - 1]), r: 3 })); }
/** columns with a label under each (at most 7 labels) */
export function cols(rows, label) {
  const n = rows.length, v = rows.map((r) => r.v), hi = Math.max(0, ...v), lo = Math.min(0, ...v), sp = hi - lo || 1, w = 360 / n, y = (q) => 4 + ((hi - q) / sp) * 80, step = Math.ceil(n / 7);
  return s('svg', { viewBox: '0 0 360 110', class: 'mi-cols', role: 'img', 'aria-label': `${label}: ${rows.slice(-7).map((r) => `${r.k} ${r.t}`).join(', ')}`, preserveAspectRatio: 'none' }, s('line', { x1: 0, x2: 360, y1: y(0), y2: y(0) }), ...rows.map((r, i) => s('rect', { x: i * w + w * 0.16, width: w * 0.68, y: Math.min(y(r.v), y(0)), height: Math.max(r.v ? 2 : 0, Math.abs(y(r.v) - y(0))), rx: Math.min(4, w * 0.2), 'data-neg': r.v < 0 ? '' : null })), ...rows.map((r, i) => (i % step === (n - 1) % step ? s('text', { x: i * w + w / 2, y: 104 }, r.k) : null)));
}

/* ------------------------------------------------------------------ the ask bar */
export function askBar(el, o) {
  css(); let ctx = { core: o.core, hub: o.hub, range: o.range || (o.core && o.core.range), go: o.go }, turn = 0;
  const box = h('div', 'mi mi-ask'), out = h('section', 'mi-ans'), form = h('form'), inp = h('input'), btn = h('button', 'go'); if (o.dock !== false) box.dataset.dock = '';
  inp.type = 'text'; inp.setAttribute('enterkeyhint', 'send'); inp.autocomplete = 'off'; inp.maxLength = 300; inp.setAttribute('aria-label', 'Ask about your data'); const ph = () => { inp.placeholder = ctx.hub && ctx.hub.name ? `Ask about ${String(ctx.hub.name).slice(0, 26)}` : 'Ask about anything here'; }; ph();
  btn.type = 'submit'; btn.setAttribute('aria-label', 'Ask'); btn.append(s('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }, s('path', { d: 'M12 19V5M5.5 11.5 12 5l6.5 6.5' })));
  form.append(inp, btn); out.hidden = true; out.setAttribute('aria-live', 'polite'); box.append(out, form); el.append(box);
  const shut = () => { out.hidden = true; clear(out); };
  const top = (t) => { const x = h('button', 'x', '\u00d7'); x.type = 'button'; x.setAttribute('aria-label', 'Close the answer'); x.addEventListener('click', shut); return h('div', 'tp', h('p', '', t), x); };
  const chips = (l) => { const b = h('div', 'mi-fol'); for (const q of l) { const c = h('button', '', q); c.type = 'button'; c.addEventListener('click', () => ask(q)); b.append(c); } return b; };
  const show = () => { if (!out.hidden) return; clear(out); out.hidden = false; out.append(top('Try one of these'), h('div', 'mi-list', A.EXAMPLES.map((q) => { const c = h('button', 'mi-row', q); c.type = 'button'; c.addEventListener('click', () => ask(q)); return c; }))); }; inp.addEventListener('focus', show);
  form.addEventListener('submit', (e) => { e.preventDefault(); const q = inp.value.trim(); if (q) ask(q); });
  document.addEventListener('keydown', onKey); function onKey(e) { if (e.key === 'Escape' && !out.hidden) { shut(); inp.blur(); } }
  if (o.dock !== false) document.addEventListener('pointerdown', onOut); function onOut(e) { if (!out.hidden && !box.contains(e.target)) shut(); }
  async function ask(q) {
    const me = ++turn; inp.value = ''; inp.blur(); clear(out); out.hidden = false; out.append(top(q), h('div', 'mi-wait')); let r, W;
    try { W = await world(ctx.core); r = await A.answer(q, W, ctx); } catch (e) { r = { text: 'That did not work. Nothing was changed. Try it in other words.', lines: [], links: [], src: [] }; }
    if (me !== turn) return r; clear(out); out.append(top(q)); const a = h('p', 'an', r.text); if (r.text.length > 170) a.dataset.long = ''; out.append(a);
    if (r.lines && r.lines.length) out.append(h('div', 'mi-list rows', r.lines.map((l) => itemLine(l))));
    if (r.workspace) { const g = h('div', 'mi-ws'); g.style.gridTemplateColumns = '1fr'; drawTiles(g, r.workspace, W, ctx.core); out.append(saveRow(r.workspace, ctx), g); }
    if (r.note) out.append(h('p', 'mi-x', r.note)); if (r.src && r.src.length) out.append(evidence(r.src));
    if (r.links && r.links.length) out.append(h('div', 'mi-acts', r.links.map((l) => link(l.label, l.href, 'mi-btn'))));
    if (r.private) out.append(h('p', 'mi-x', 'From this phone only. Nothing was sent.')); if (r.follow && r.follow.length) out.append(chips(r.follow)); out.scrollTop = 0; return r;
  }
  return { ask, show, set(x) { ctx = { ...ctx, ...x }; ph(); }, close: shut, el: box, unmount() { turn++; document.removeEventListener('keydown', onKey); document.removeEventListener('pointerdown', onOut); box.remove(); } };
}
/** the answer in the shell's own sheet: question on top, answer under it, the next question at the bottom */
export function askSheet({ text, hub, core, range, go }) {
  css(); const el = h('div'), bar = askBar(el, { core, hub, range, go, dock: false }); core.sheet('Ask your data', el);
  const d = el.closest('dialog'); if (d) d.addEventListener('close', () => bar.unmount(), { once: true }); return text ? bar.ask(text) : bar.show();
}
export function saveRow(w, ctx) {
  const n = h('input', 'mi-name'), b = h('button', 'mi-btn is-main', 'Save this workspace'), r = h('div', '', n, h('div', 'mi-acts', b)); n.value = w.name; n.maxLength = 60; n.setAttribute('aria-label', 'Name of the workspace'); b.type = 'button';
  b.addEventListener('click', () => { const x = A.workspaces.save({ ...w, name: n.value.trim() || w.name }); if (!x) { b.textContent = 'This phone did not let me save it'; return; } window.dispatchEvent(new CustomEvent('intel:workspaces')); clear(r); r.append(h('div', 'mi-acts', h('span', 'mi-s', 'Saved on this phone.'), link('Open it', `hub.html?id=executive&ws=${encodeURIComponent(x.id)}`, 'mi-btn'))); }); return r;
}

/* ------------------------------------------------------------------ the panels of a workspace */
const TILE = {
  free7: (W) => { if (!W.me.has.plan) return none('Your Planner is empty on this phone.', 'planner.html'); const l = [0, 1, 2, 3, 4, 5, 6].map((k) => { const d = P.addDays(W.today, k), m = P.freeLeft(d, W.me.plan, W.me.tasks, W.min, W.today); return { k: P.WD[P.dow(d)], v: m, t: hours(m) }; }); return big(hours(l.reduce((a, x) => a + x.v, 0)), 'not booked, between waking and sleeping', cols(l, 'Free time'), mine('plan')); },
  profit: (W) => { if (!W.me.has.money && !W.files.truth) return none('No money entries on this phone.', 'money.html'); const M = F.months(W.files.truth, W.me.money, W.now / 1000, 6), c = M[5]; if (!M.some((m) => m.bizIn || m.bizCost)) return none('No business income or cost is entered yet.', 'money.html'); return big(usd(c.operating, true), `this month: ${usd(c.bizIn)} in, ${usd(c.bizCost)} of costs`, cols(M.map((m) => ({ k: m.label, v: m.operating, t: usd(m.operating) })), 'Business result by month'), mine('money')); },
  research: (W) => { const c = W.files.research && W.files.research.counts, l = B.researchNews(W, W.now - 45 * 864e5).slice(0, 3); if (!c) return none('The research list did not load.'); return [big(String(c.lead), `leads still open. ${c.rejected} ideas rejected, ${c.live} live`, null, src(W, 'research')), list(l.map((e) => ({ text: e.title, sub: P.dayShort(e.day), href: e.href })))]; },
  priorities: (W) => list(J.priorities(W, W.prefs).slice(0, 4).map(it), 'Nothing asks for you.'), stuck: (W) => list(J.bottlenecks(W).slice(0, 3).map((x) => ({ text: x.title, sub: x.next, href: x.href })), 'Nothing is stuck.'), chances: (W) => list(J.opportunities(W).slice(0, 3).map((x) => ({ text: x.title, sub: x.benefit, href: x.href })), 'Nothing stands out.'), unusual: (W) => { const a = J.anomalies(W); return list(a.items.slice(0, 3).map(it), `Nothing unusual in ${plural(a.checked, 'check')}.`); },
  links: (W) => { const C = connections(W); return list(C.pairs.filter((p) => p.level !== 'none').slice(0, 3).map((p) => ({ text: linkWords(p).line, sub: `${LEVEL[p.level]}, ${linkWords(p).size}`, href: 'hub.html?id=connections' })), C.checked ? 'No link holds up yet.' : 'Too few days on file.'); },
  accounts: (W) => list(arr(W.files.board && W.files.board.accounts).filter((a) => a.status === 'live' && num(a.room) != null).map((a) => ({ text: `${a.name}: ${usd(a.room)} of room`, sub: a.to_pass != null ? `${usd(a.to_pass)} to pass. Simulated` : 'Funded, simulated', href: '../board/' })), 'The PC report did not load.'),
  edge: (W) => { const E = W.files.dash && W.files.dash.edge; return E && E.now ? list([{ text: `LIT: $${E.now.pf.toFixed(2)} made for every $1 lost`, sub: 'Replay, last 40 sessions', href: 'trading.html', tone: E.light === 'RED' ? 'bad' : '' }, ...(E.atlas && num(E.atlas.pf_r40) != null ? [{ text: `ATLAS: $${E.atlas.pf_r40.toFixed(2)} made for every $1 lost`, sub: 'Replay, last 40 sessions', href: 'trading.html' }] : [])]) : none('The strategy tests did not load.'); },
  goals: (W) => sec(W, 'week', 'goals'), schedule: (W) => { const f = (d, w) => B.schedule(W, d).map((x) => ({ text: x.text, sub: `${w}${x.at ? ', ' + P.fmtTime(x.at) : ''}`, href: 'planner.html' })); return list([...f(W.today, 'Today'), ...f(P.addDays(W.today, 1), 'Tomorrow')].slice(0, 6), W.me.has.plan ? 'Nothing is planned.' : 'Your Planner is empty on this phone.'); },
  bills: (W) => list(F.upcoming(W.me.money, W.now / 1000, 31).slice(0, 5).map((b) => ({ text: `${b.label}: ${usd(b.usd)}`, sub: P.dayShort(b.due), href: 'money.html' })), 'No bills are entered.'), subs: (W) => { const l = W.me.money.recur.filter((r) => !r.end || r.end >= W.today.slice(0, 7)).sort((a, b) => b.usd - a.usd); return l.length ? [big(usd(l.reduce((a, r) => a + r.usd, 0)), 'a month in fixed costs', null, mine('money')), list(l.slice(0, 4).map((r) => ({ text: `${r.label}: ${usd(r.usd)}`, href: 'money.html' })))] : none('No fixed costs are entered.', 'money.html'); },
  clients: (W) => list(B.clientsNow(W).slice(0, 4).map((x) => ({ text: x.title, sub: x.why, href: x.href, tone: x.tone })), W.me.offers.clients.length ? 'No client needs you right now.' : 'No clients are entered on this phone.'), news: (W) => list(B.releases(W, 45).slice(0, 4).map((e) => ({ text: e.title, sub: `${P.dayShort(e.date)}, ${P.fmtTime(e.time)} ET`, href: 'hubs/calendar.html' })), 'No big release is on file.'), changes: (W) => list(W.events.slice(0, 4).map((e) => ({ text: e.title, sub: P.dayShort(e.day), href: e.href })), 'No change is on file.'),
};
const it = (x) => ({ text: x.title, sub: x.why, href: x.href });
const none = (t, href) => h('p', 'mi-empty', t, ' ', href ? link('Add it', href) : null);
const list = (l, empty) => (l.length ? h('div', 'mi-list', l.map(itemLine)) : none(empty || 'Nothing on file.'));
const big = (v, w, pic, sr) => h('div', '', h('p', 'big', v), h('p', 'mi-s', w), pic, sr ? evidence([sr]) : null);
const sec = (W, k, id) => { const x = B.brief(k, W, { order: [id], off: [], long: true }).sections.find((q) => q.id === id); return x ? list(x.items) : none('Nothing on file yet.', 'planner.html'); };
export function drawTiles(el, w, W, core, onDrop) {
  for (const t of w.tiles) {
    const b = h('section', '', h('div', 'hd', h('h3', 'mi-t', t.title))); el.append(b); if (onDrop) { const x = h('button', 'mi-link', 'Remove'); x.type = 'button'; x.setAttribute('aria-label', `Remove ${t.title}`); x.addEventListener('click', () => onDrop(t)); b.firstChild.append(x); }
    try {
      if (t.t === 's') b.append(...[TILE[t.id] ? TILE[t.id](W) : none('This panel is gone.')].flat().filter(Boolean));
      else if (t.t === 'd') { const p = daily(W).find((x) => x.id === t.id), R = J.rangeOf('30d', W.today); if (!p) { b.append(none('Not recorded on this phone yet.', 'planner.html')); continue; } const q = J.period(W, t.id, R), f = (v) => (p.unit === '$' ? usd(v) : p.unit === 'min' ? hours(v) : `${Math.round(v * 10) / 10}${p.unit === 'pts' ? ' points' : ''}`), avg = t.id === 'nqrange', ds = Object.keys(p.days).sort().slice(-21).map((d) => ({ k: String(+d.slice(8)), v: p.days[d], t: f(p.days[d]) })); b.append(big(q.now == null ? 'None' : f(avg ? q.now / q.n : q.now), avg ? 'on a usual day, last 30 days' : q.prev != null ? `in 30 days, ${f(q.prev)} in the 30 before` : 'in the last 30 days', cols(ds, p.label), p.private ? mine(p.src) : src(W, p.src))); }
      else if (t.t === 'm' && core && core.metric) core.metric(t.id).then((m) => { b.append(m && m.value != null ? big(m.text, m.note || m.how || '', m.series.length > 2 ? cols(m.series.slice(-21).map((p) => ({ k: String(+String(p[0]).slice(8, 10)), v: +p[1], t: core.fmt.value(+p[1], m.unit) })), m.label) : null, { label: (m.source && m.source.name) || 'Olympus', at: num(Date.parse(m.at)) }) : none(m && m.need ? `Not there yet. ${m.need}` : 'No number yet.')); }).catch(() => b.append(none('No number yet.')));
    } catch (e) { b.append(none('This panel could not be read.')); }
  }
}
