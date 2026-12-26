/* AGENCY HQ page (ES module; a-hq 12-26): the owner's cockpit on top of agency/index.html. The maths is hqcore.js (pure, tested in node).
 * Reads   ./sections.json (which pages are live), ./hq_data.json (price book, estimates, preview sites), ../renaissance/agency_bot.json (the nightly
 *         bot's public file), and on this phone: agency.bot.v1 + agency.bot.calls (his yes / no and call results from the Agency tab), agency.offers.v1.
 * Writes  only on this phone: agency.hq.deals.v1 (his shops), agency.hq.moves.v1, agency.hq.week.v1, agency.hq.pick.v1,
 *         agency.hq.log.v1 (one line per call, proposal and client).
 * Sends nothing, dials nothing. Text only through textContent. window.AGENCY_HQ is the test hook. */
import * as Q from './hqcore.js?v=1';

const $ = (id) => document.getElementById(id), NS = 'http://www.w3.org/2000/svg';
const H = { ready: false, last: null, Q };
window.AGENCY_HQ = H;
let top = null, deskBook = null, bot = null, data = Q.normData(null), sections = [], sums = {}, deals = Q.normDeals(null), pick = { pkg: '', pace: 3 }, P = null, M = null, more = false, openStages = new Set(), openDeal = '', openEdit = '', log = [], mem = {};

function get(k) { try { const r = localStorage.getItem(k); return r ? JSON.parse(r) : mem[k] || null; } catch (_) { return mem[k] || null; } }
function put(k, v) { mem[k] = v; try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (_) { return false; } }
async function getJSON(u) { try { const r = await fetch(u, { cache: 'no-cache' }); return r.ok ? await r.json() : null; } catch (_) { return null; } }
function today() { const d = new Date(), z = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}`; }
const dayWord = (ymd) => { const n = Q.daysBetween(today(), ymd); if (n === 0) return 'today'; if (n === 1) return 'tomorrow'; const [y, m, d] = ymd.split('-').map(Number); return new Date(y, m - 1, d).toLocaleDateString('en-US', n > 1 && n < 7 ? { weekday: 'long' } : { month: 'short', day: 'numeric' }); };

function h(tag, a, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(a || {})) { if (v == null || v === false) continue; if (k === 'text') e.textContent = v; else if (k === 'on') e.addEventListener('click', v); else if (k === 'class') e.className = v; else e.setAttribute(k, v === true ? '' : v); }
  for (const c of kids) if (c != null) e.append(c);
  return e;
}
function v(tag, a, ...kids) { const e = document.createElementNS(NS, tag); for (const [k, x] of Object.entries(a || {})) e.setAttribute(k, x); for (const c of kids) if (c) e.append(c); return e; }
const setText = (id, t) => { $(id).textContent = t; };

// a phone reads the page top to bottom; a wide screen gets two columns that fill evenly (moved once, before the first paint)
{
  const box = $('hq'), parts = [...box.children].filter((e) => !e.classList.contains('hq-street')), right = new Set(['hqAll', 'hqPlan', 'hqTeamBox']), cols = [0, 1].map(() => h('div', { class: 'hq-col' })), wide = matchMedia('(min-width: 900px)');
  const place = () => { if (!wide.matches) { cols.forEach((c) => c.remove()); box.append(...parts); return; } cols[0].append(...parts.filter((e) => !right.has(e.id))); cols[1].append(...parts.filter((e) => right.has(e.id))); box.append(...cols); };
  place(); wide.addEventListener('change', place);
}

// ---------------------------------------------------------------------------------------------- the street: one shop per client it takes
/** kinds = 'lit' (paying), 'warm' (talking or has the proposal), 'off'. Same street every time: the look of shop i never changes. */
function street(kinds) {
  const n = kinds.length, W = 400, wide = window.innerWidth >= 900, cols = n <= 20 ? Math.max(6, Math.ceil(n / 2)) : n <= 40 ? 14 : 17, rowsN = Math.ceil(n / cols);
  const w = Math.min(46, (W - 16) / cols), hgt = rowsN > 2 ? 32 : wide ? 50 : 54, gap = rowsN > 2 ? 9 : 16, top = 8, Hh = top + rowsN * (hgt + gap) + 2;
  const svg = v('svg', { viewBox: `0 0 ${W} ${Hh}`, 'aria-hidden': 'true', focusable: 'false' });
  svg.append(v('defs', {}, v('radialGradient', { id: 'hqGlow' }, v('stop', { offset: 0, class: 'g0' }), v('stop', { offset: 1, class: 'g1' })), v('linearGradient', { id: 'hqLit', x1: 0, y1: 0, x2: 0, y2: 1 }, v('stop', { offset: 0, class: 'l0' }), v('stop', { offset: 1, class: 'l1' }))));
  kinds.forEach((k, i) => {
    const row = Math.floor(i / cols), inRow = Math.min(cols, n - row * cols), x0 = (W - inRow * w) / 2 + (i % cols) * w, base = top + (row + 1) * hgt + row * gap;
    // roof x front x height: no two of the first 24 shops are the same house
    const roof = i % 6, front = (i * 3 + Math.floor(i / 6)) % 4, tall = hgt * [0.8, 0.96, 0.86, 1, 0.76, 0.9, 0.82][i % 7], x = x0 + 1, ww = w - 2, y = base - tall, sh = Math.min(tall * 0.5, 22), X = (f) => x + ww * f;
    const g = v('g', { class: 'shop ' + k, 'data-i': i, 'data-look': `${roof}-${front}` });
    if (!k.startsWith('off')) g.append(v('ellipse', { class: 'pool', cx: x0 + w / 2, cy: base + 2, rx: w * 0.95, ry: gap * 0.75 }));
    g.append(v('path', { class: 'wall', d: `M${x} ${base}V` + [`${y + 6}L${X(0.5)} ${y - 4}L${X(1)} ${y + 6}`, `${y}H${X(1)}`, `${y + 4}H${X(0.2)}V${y - 1}H${X(0.8)}V${y + 4}H${X(1)}`, `${y + 7}L${X(0.14)} ${y - 1}H${X(0.86)}L${X(1)} ${y + 7}`, `${y + 7}Q${X(0.5)} ${y - 9} ${X(1)} ${y + 7}`, `${y - 2}L${X(1)} ${y + 6}`][roof] + `V${base}Z` }));
    if (roof === 1) g.append(v('path', { class: 'trim', d: `M${x - 0.5} ${y}H${X(1) + 0.5}` }));
    const up = tall - sh - 14;                                   // the flat above the shop, when there is room for it
    if (up > 5) for (const [f, wide2] of [[[0.2, 0.15], [0.42, 0.15], [0.64, 0.15]], [[0.18, 0.26], [0.56, 0.26]], [[0.3, 0.4]], [[0.16, 0.12], [0.34, 0.12], [0.54, 0.12], [0.72, 0.12]]][(roof + front) % 4]) g.append(v('rect', { class: 'flat', x: X(f), y: y + 8, width: ww * wide2, height: Math.min(up, 8), rx: 0.6 }));
    const sy = base - sh - 1, glass = [[[0.32, 0.6]], [[0.08, 0.6]], [[0.06, 0.32], [0.62, 0.32]], [[0.08, 0.84]]][front], door = [0.06, 0.74, 0.41, 0.68][front];
    g.append(front === 3 ? v('path', { class: 'sign', d: `M${X(0.06)} ${sy - 4}H${X(0.94)}L${X(1)} ${sy + 1}H${x}Z` }) : v('rect', { class: 'sign', x: X(0.06), y: sy - 4.5, width: ww * 0.88, height: 3.4, rx: 1 }));
    for (const [f, q] of glass) g.append(v('rect', { class: 'glass', x: X(f), y: sy + 1.5, width: ww * q, height: sh - 4, rx: 0.8 }));
    g.append(v('rect', { class: 'door', x: X(door), y: sy + 1.5, width: ww * 0.18, height: sh - 0.5, rx: 0.8 }));
    svg.append(g);
  });
  for (let r = 0; r < rowsN; r++) svg.append(v('path', { class: 'kerb', d: `M0 ${top + (r + 1) * hgt + r * gap}H${W}` }));
  return svg;
}
function drawStreet() {
  const p = Q.pkg(data, pick.pkg), left = Q.toGo(Q.GOAL, M.mrr, p), warm = Math.min(left, M.warm), all = M.clients + left;
  const per = Math.max(1, Math.ceil(all / 68)), kinds = [];
  for (let i = 0; i < Math.ceil(all / per); i++) kinds.push(i < M.clients / per ? 'lit' : i < (M.clients + warm) / per ? 'warm' : kinds.includes('off') || kinds.includes('off next') ? 'off' : 'off next');
  setText('hqMrr', Q.usd(M.mrr));
  setText('hqToGo', !p ? 'No signal, so no prices yet. Your own shops are below.' : left ? `${Q.plural(left, M.clients ? 'more client' : 'client')} at ${Q.usd(p.monthly)} a month ${left === 1 ? 'gets' : 'get'} you there.${M.clients ? ` You have ${M.clients} signed.` : ''}${M.later ? ` ${Q.usd(M.later)} of it starts on launch day.` : ''}` : `You are there, with ${Q.plural(M.clients, 'client')}.`);
  $('hqView').replaceChildren(...(kinds.length ? [street(kinds)] : []), h('p', { class: 'sr', text: `${M.clients} lit windows for paying clients, ${warm} dim ones for shops you are talking to, ${left - warm} dark ones to go.` }));
  $('hqPicks').replaceChildren(...data.packages.map((x) => h('button', { type: 'button', 'aria-pressed': String(x.id === p.id), 'data-pkg': x.id, on: () => { pick.pkg = x.id; put(Q.PICK_KEY, pick); drawStreet(); drawPlan(); const b = $('hqPicks').querySelector(`[data-pkg="${x.id}"]`); if (b) b.focus({ preventScroll: true }); } },
    h('b', { text: x.name }), h('small', { text: `${Q.usd(x.monthly)} a month` }))));
}

// ---------------------------------------------------------------------------------------------- today's 3 moves
function drawMoves() {
  const now = new Date(), t = today(), raw = get(Q.MOVES_KEY) || {}, st = raw.d === t && Array.isArray(raw.done) ? raw : { d: t, done: [], at: 0 };
  const list = Q.moves({ pipe: P, bot, data, sections, offersSummary: sums.offers, today: t, dow: now.getDay(), hour: now.getHours() });
  const kept = Array.isArray(st.done) ? st.done.filter((d) => d && typeof d === 'object' && typeof d.id === 'string') : [];
  const from = Math.max(0, Q.num(st.at) || 0), fresh = list.filter((m) => !kept.some((d) => d.id === m.id)), doneNow = kept.slice(from), shown = [...doneNow.slice(-3), ...fresh].slice(0, 3);
  const save = (done, at) => { put(Q.MOVES_KEY, { d: t, done, at }); drawMoves(); };
  $('hqMoves').replaceChildren(...shown.map((m, i) => {
    const done = kept.some((d) => d.id === m.id);
    const tick = h('button', { type: 'button', class: 'hq-tick', 'aria-pressed': String(done), 'data-move': m.id, 'aria-label': (done ? 'Not done: ' : 'Done: ') + m.text, on: () => { const at = [...$('hqMoves').children].indexOf(tick.closest('li')); save(done ? kept.filter((d) => d.id !== m.id) : [...kept, { id: m.id, text: m.text }], from); const li = $('hqMoves').children[at]; if (li) li.querySelector('.hq-tick').focus({ preventScroll: true }); } }, h('span', { 'aria-hidden': 'true', text: done ? '\u2713' : String(i + 1) }));
    const act = done ? null : m.deal && !m.href ? h('button', { type: 'button', class: 'hq-act', text: m.go, on: () => showDeal(m.deal) }) : m.href ? h('a', { class: 'hq-act', href: m.href, text: m.go }) : null;
    if (act && i === shown.findIndex((x) => !kept.some((d) => d.id === x.id))) act.classList.add('main');
    return h('li', { class: done ? 'done' : '' }, tick, h('div', {}, h('p', { class: 'hq-mt', text: m.text }), done ? null : h('p', { class: 'hq-mw', text: m.why }), act));
  }));
  if (!shown.length) { setText('hqMovesN', ''); $('hqMovesFoot').replaceChildren(h('span', { text: 'The list did not load. ' }), h('button', { type: 'button', class: 'hq-link', text: 'Try again', on: () => location.reload() })); return; }
  const nDone = shown.filter((m) => kept.some((d) => d.id === m.id)).length, mins = shown.reduce((a, m) => a + (kept.some((d) => d.id === m.id) ? 0 : m.mins || 0), 0);
  setText('hqMovesN', nDone === shown.length ? 'All done' : mins ? `about ${mins} min` : '');
  const foot = $('hqMovesFoot');
  if (nDone === shown.length && shown.length) foot.replaceChildren(h('span', { text: 'That is today. Rest, or ' }), fresh.length ? h('button', { type: 'button', class: 'hq-link', text: 'take 3 more', on: () => save(kept, kept.length) }) : h('span', { text: 'come back tomorrow.' }));
  else foot.textContent = 'Nothing is sent or called from here. You do each one.';
}

// ---------------------------------------------------------------------------------------------- the pipeline
const NEXT = { call: [['Interested', { stage: 'talk' }], ['No answer', 'again'], ['Not now', { stage: 'lost' }]], talk: [['Proposal sent', 'sent'], ['Not now', { stage: 'lost' }]], prop: [['They said yes', { stage: 'won' }], ['Not now', { stage: 'lost' }]], won: [], lost: [['Try them again', { stage: 'call' }]] };
function note(rows) { if (!rows.length) return; log = Q.normLog([...log, ...rows]); put(Q.LOG_KEY, log); }
function change(id, patch, word) {
  const before = deals, was = log, seen = new Set(openStages), b = P.rows.flatMap((r) => r.items).find((d) => d.id === id) || {};
  const base = deals.deals[id] ? {} : { name: b.name, town: b.town, trade: b.trade, setup: b.setup, monthly: b.monthly };
  deals = Q.setDeal(deals, id, { ...base, ...patch }, today());
  const kept = put(Q.DEALS_KEY, deals);
  note(Q.logFor(id, deals.deals[id] && before.deals[id] ? before.deals[id].stage : '', patch.stage || (b.stage || ''), !!patch.tries, today()));
  if (patch.stage) { openStages.add(patch.stage); if (b.stage && b.stage !== patch.stage && P.by[b.stage].n < 2) openStages.delete(b.stage); }
  paint();
  toast(word + (kept ? '' : ' This phone would not save it.'), () => { deals = before; log = was; openStages = seen; put(Q.LOG_KEY, log); put(Q.DEALS_KEY, deals); paint(); });
}
function act(d, what) {
  if (what === 'again') return change(d.id, { tries: (d.tries || 0) + 1, next: nextWorkday(1) }, `Try ${d.name} again ${dayWord(nextWorkday(1))}.`);
  if (what === 'sent') return change(d.id, { stage: 'prop', next: nextWorkday(3) }, `Follow up with ${d.name} ${dayWord(nextWorkday(3))}.`);
  const words = { talk: 'is talking to you', won: 'is a client. A window is lit', lost: 'is on hold', call: 'is back on your call list' };
  return change(d.id, { ...what, next: '' }, `${d.name} ${words[what.stage]}.`);
}
/** a shop he marked as won here goes on the client desk once, with what is known; the form, the dates and the reports are there */
async function toDesk(d) {
  try { const S = await import('./portal/deskstore.js?v=1'), r = await S.put({ name: d.name, town: d.town || '', trade: d.trade || '', package: d.pkg || 'starter' }); if (d.dep && !r.p.done.deposit) { const l = S.read(), p = l.find((x) => x.id === r.p.id); S.K.setStep(p, 'deposit', true); S.write(l); } location.href = 'portal/desk.html#' + r.p.id; } catch (_) { toast('The client desk could not be opened. Try again with a signal.'); }
}
function nextWorkday(n) { let t = today(); for (let i = 0; i < n;) { t = Q.addDays(t, 1); const w = new Date(t + 'T12:00:00Z').getUTCDay(); if (w > 0 && w < 6) i++; } return t; }
function dealRow(d) {
  const site = data.sites[d.id], own = d.stage !== 'decide' && !d.from,
    where = { offers: 'from Offers', desk: d.paying ? 'live' : d.dep ? 'being built' : 'waiting for the first payment', close: 'in the closing room' }[d.from], late = d.next && d.next <= today();
  const meta = [d.trade, d.town, d.next ? (d.stage === 'won' ? '' : (d.next < today() ? 'was due ' : d.next === today() ? 'due ' : 'next ') + dayWord(d.next)) : '', d.tries ? Q.plural(d.tries, 'try', 'tries') : '', where || ''].filter(Boolean).join(' \u00b7 ');
  const body = h('div', { class: 'hq-deal-in' });
  if (d.why) body.append(h('p', { class: 'hq-mw', text: d.why }));
  if (d.note) body.append(h('p', { class: 'hq-mw', text: d.note }));
  if (d.stage === 'won' && own && d.setup) body.append(h('button', { type: 'button', class: 'btn', 'aria-pressed': String(!!d.dep), text: d.dep ? '\u2713 Deposit is in' : `Mark the ${Q.usd(d.setup * data.deposit_pct / 100)} deposit as paid`, on: () => change(d.id, { dep: !d.dep }, d.dep ? 'Deposit marked as open.' : 'Deposit marked as paid.') }));
  if (NEXT[d.stage] && own && NEXT[d.stage].length) body.append(h('div', { class: 'hq-btns' }, ...NEXT[d.stage].map(([t, w], i) => h('button', { type: 'button', class: 'btn' + (i ? '' : ' primary'), text: t, on: () => act(d, w) }))));
  const links = [];
  if (d.stage !== 'won' && !d.from) links.push(h('a', { href: 'https://www.google.com/search?q=' + encodeURIComponent([d.name, d.town, 'phone number'].filter(Boolean).join(' ')), target: '_blank', rel: 'noopener noreferrer', text: 'Find the number' }));
  if (d.stage === 'call') links.push(h('a', { href: 'call.html', text: 'What to say' }));
  if (site) links.push(h('a', { href: site, text: 'See the site made for them' }));
  if (d.stage !== 'won' && d.stage !== 'decide') links.push(h('a', { href: 'melt.html#' + new URLSearchParams({ n: d.name, t: d.trade || '', w: d.town || '' }), text: 'Before and after' }));
  const room = Q.findSection(sections, 'close'), off = Q.findSection(sections, 'offers');
  if (d.from === 'offers' && off && off.live) links.push(h('a', { href: off.href, text: 'Open Offers' }));
  if ((d.stage === 'talk' || d.stage === 'prop') && room && room.live) links.push(h('a', { href: room.href + Q.closeTail(d), text: d.stage === 'talk' ? 'Write the proposal' : 'Open the proposal' }));
  if (d.desk) body.append(h('a', { class: 'btn primary', href: 'portal/desk.html#' + encodeURIComponent(d.desk), text: 'Open on the client desk' }));
  else if (d.stage === 'won' && own) body.append(h('button', { type: 'button', class: 'btn primary', text: 'Put them on the client desk', on: () => toDesk(d) }));
  if (links.length) body.append(h('p', { class: 'hq-links' }, ...links));
  if (own) body.append(editor(d));
  const det = h('details', { class: 'hq-deal', 'data-deal': d.id, open: openDeal === d.id }, h('summary', {}, h('span', { class: 'hq-dn' }, h('b', { text: d.name }), h('small', { class: late ? 'late' : '', text: meta })), h('em', { text: d.year ? Q.usd(d.year) : 'no price' })), body);
  det.addEventListener('toggle', () => { if (det.open) openDeal = d.id; else if (openDeal === d.id) openDeal = ''; });
  return det;
}
function editor(d) {
  const f = (label, el) => h('label', { class: 'fld' }, h('span', { text: label }), el);
  const set = (el, fn) => { el.addEventListener('change', fn); return el; };
  const box = h('select', { name: 'pkg' }, ...data.packages.map((p) => h('option', { value: p.id, text: p.name }))); box.value = Q.pkg(data, d.pkg) ? Q.pkg(data, d.pkg).id : '';
  const n = (key, val) => set(h('input', { type: 'number', inputmode: 'numeric', min: 0, max: 100000, value: val }), (e) => { const x = Q.num(e.target.value); if (x == null || x < 0) { e.target.value = val; return; } change(d.id, { [key]: Math.round(x) }, 'Price saved.'); });
  const note = set(h('textarea', { rows: 2, maxlength: 600, placeholder: 'Who you spoke to, what they said' }), (e) => change(d.id, { note: e.target.value }, 'Note saved.')); note.value = d.note || '';
  const det = h('details', { class: 'hq-edit', open: openEdit === d.id }, h('summary', { text: 'Price, date and note' }), h('div', { class: 'hq-form' },
    f('Package', set(box, () => { const p = Q.pkg(data, box.value); change(d.id, { pkg: p.id, setup: p.setup, monthly: p.monthly }, `${p.name}: ${Q.usd(p.setup)} + ${Q.usd(p.monthly)} a month.`); })),
    f('Follow up on', set(h('input', { type: 'date', value: d.next || '' }), (e) => change(d.id, { next: e.target.value }, e.target.value ? `Follow up ${dayWord(e.target.value)}.` : 'Date removed.'))),
    f('To start ($)', n('setup', d.setup)), f('Each month ($)', n('monthly', d.monthly)),
    h('label', { class: 'fld hq-wide' }, h('span', { text: 'Note' }), note),
    d.auto || (bot && bot.queue.some((q) => q.id === d.id)) ? null : h('button', { type: 'button', class: 'hq-link hq-wide', text: 'Remove this shop', on: () => { const before = deals; deals = Q.dropDeal(deals, d.id); put(Q.DEALS_KEY, deals); paint(); toast(`${d.name} removed.`, () => { deals = before; put(Q.DEALS_KEY, deals); paint(); }); } })));
  det.addEventListener('toggle', () => { if (det.open) openEdit = d.id; else if (openEdit === d.id) openEdit = ''; });
  return det;
}
function drawPipe() {
  const top = Math.max(1, ...P.rows.filter((r) => r.id !== 'decide' && r.id !== 'lost').map((r) => r.usd));
  setText('hqPipeN', M.open ? `${Q.usd(M.open)} open` : M.clients ? Q.plural(M.clients, 'client') : 'Nothing open yet');
  $('hqStages').replaceChildren(...P.rows.map((r) => {
    if (r.id === 'lost' && !r.n) return null;
    const dim = r.id === 'decide' || r.id === 'lost', full = r.items.length > 6 && !openStages.has(r.id + '+');
    const kids = r.id === 'decide' && r.n ? [h('a', { class: 'btn primary', href: '../renaissance/agency.html', text: 'Say yes or no, one by one' })] : [];
    const list = (full ? r.items.slice(0, 5) : r.items).map(dealRow);
    if (full) list.push(h('button', { type: 'button', class: 'btn', text: `Show all ${r.n}`, on: () => { openStages.add(r.id + '+'); drawPipe(); } }));
    const det = h('details', { class: 'hq-stage' + (dim ? ' dim' : '') + (r.n ? '' : ' none'), 'data-stage': r.id, open: openStages.has(r.id) },
      h('summary', {}, h('span', { class: 'hq-sn', text: r.label }), h('b', { text: r.id === 'decide' && !bot ? '\u2013' : String(r.n) }), h('em', { text: r.n ? Q.usd(r.usd) : '' }), dim ? null : h('i', { 'aria-hidden': 'true', style: `--p:${r.usd ? Math.max(3, Math.round(100 * r.usd / top)) : 0}%` })),
      h('div', { class: 'hq-stage-in' }, ...(r.n ? [...kids, ...list] : [h('p', { class: 'hq-mw', text: r.id === 'decide' && !bot ? 'The nightly shop list did not load.' : r.empty })])));
    det.addEventListener('toggle', () => { if (det.open) openStages.add(r.id); else openStages.delete(r.id); });
    return det;
  }).filter(Boolean));
  const sc = Q.score(log, today()), did = [[sc.week.call, 'call', 'calls'], [sc.week.prop, 'proposal', 'proposals'], [sc.week.won, 'client', 'clients']].filter((x) => x[0]);
  setText('hqPipeCap', (did.length ? 'This week: ' + did.map((x) => Q.plural(...x)).join(', ') + '. ' : '') + 'First-year dollars if they sign, not cash until they pay.');
  const n = Object.keys(deals.deals).length;
  setText('hqKeepN', n ? Q.plural(n, 'shop') : 'empty');
}
function showDeal(id) {
  const r = P.rows.find((x) => x.items.some((d) => d.id === id)); if (!r) return;
  openStages.add(r.id); if (r.items.findIndex((d) => d.id === id) > 4) openStages.add(r.id + '+'); openDeal = id; drawPipe();
  const el = document.querySelector(`[data-deal="${CSS.escape(id)}"]`); if (!el) return;
  el.scrollIntoView({ block: 'center' }); el.querySelector('summary').focus({ preventScroll: true });
}

// ---------------------------------------------------------------------------------------------- how long it takes
function drawPlan() {
  const p = Q.pkg(data, pick.pkg); if (!p) { setText('hqPlanSay', 'The price list did not load.'); return; }
  const n = pick.pace, R = Q.road({ mrr: M.mrr, perMonth: n, p, churn: data.rates.churn, goal: Q.GOAL, months: 12 }), top = Math.max(Q.GOAL * 1.12, ...R.rows.map((r) => r.all));
  setText('hqPlanPick', p.name); setText('hqPaceT', `${Q.plural(n, 'new client')} a month`); $('hqPace').value = String(n);
  const mth = (m) => (m === 1 ? 'the first month' : `month ${m}`);
  const G5 = Q.usd(Q.GOAL) + ' a month';
  setText('hqPlanSay', 'Estimate: ' + (!R.total ? `${G5} is over 5 years away at this pace.` : R.total === R.alone ? `${G5} in ${mth(R.total)}.` : `${G5} in ${mth(R.total)} with setup fees${R.alone ? `, in ${mth(R.alone)} from monthly plans alone` : '. Monthly plans alone take over 5 years'}.`));
  $('hqChart').setAttribute('aria-label', `The next 12 months at ${n} a month: month 6 ${Q.usd(R.rows[5].all)}, month 12 ${Q.usd(R.rows[11].all)}, of which ${Q.usd(R.rows[11].plans)} is monthly plans.`);
  $('hqChart').replaceChildren(h('div', { class: 'hq-goal', style: `bottom:${100 * Q.GOAL / top}%` }, h('span', { text: Q.usd(Q.GOAL) })), h('div', { class: 'hq-bars' }, ...R.rows.map((r) => h('div', { class: r.all >= Q.GOAL ? 'on' : '' }, h('i', { class: 'bar-f', style: `height:${100 * r.setup / top}%` }), h('i', { class: 'bar-p', style: `height:${100 * r.plans / top}%` })))),
    h('div', { class: 'hq-axis' }, h('span', { text: 'Month 1' }), h('span', { text: '6' }), h('span', { text: '12' })));
  const sc = Q.score(log, today()), dials = n * (sc.own || data.rates.dials), a = [];
  a.push(h('span', { class: 'hq-key key-p', text: 'Monthly plans' }), h('span', { class: 'hq-key', text: 'Setup fees' }));
  $('hqPlanNote').replaceChildren(...a);
  setText('hqPlanIf', `If ${Q.plural(n, 'new client')} ${n === 1 ? 'signs' : 'sign'} every month and ${Math.round(data.rates.churn * 100)}% of clients leave. ${dials ? `That takes about ${dials} calls a month, ${Math.ceil(dials / data.rates.days)} a workday${sc.own ? ` (your own rate: one client in ${sc.own} of ${sc.calls} calls)` : ''}. ` : ''}Not a promise.`);
}

// ---------------------------------------------------------------------------------------------- services, team, week
const names = (r) => r.slice(0, 3).map((x, i) => (i ? x.title.charAt(0).toLowerCase() + x.title.slice(1) : x.title)).join(', ') + (r.length > 3 ? ` and ${r.length - 3} more` : '');
function drawSections() {
  const all = sections.flatMap((g) => g.rows), live = all.filter((r) => r.live).length;
  setText('hqAllN', all.length ? `${live} ready` : '');
  if (!all.length) { $('hqGroups').replaceChildren(h('p', { class: 'hq-mw', text: 'The list did not load. It comes back with your signal.' })); return; }
  $('hqGroups').replaceChildren(...sections.map((g) => { const on = g.rows.filter((r) => r.live), off = g.rows.filter((r) => !r.live);
    return h('details', { class: 'hq-group', 'data-group': g.id }, h('summary', {}, h('span', { text: g.title }), h('small', { text: names(on.length ? on : g.rows) + (off.length && on.length ? `. ${off.length} not ready yet` : '') })),
      h('ul', {}, ...[...on, ...off].map((r) => h('li', {}, r.live ? h('a', { class: 'hq-row', href: r.href, 'data-sec': r.id }, h('b', { text: r.title }), h('small', { text: (sums[r.id] && sums[r.id].label) || r.line }))
        : h('div', { class: 'hq-row soon', 'data-sec': r.id }, h('b', { text: r.title }), h('small', { text: r.line }), h('em', { text: 'Not ready yet' }))))));
  }));
}
function drawTeam() {
  const T = Q.team({ bot, data, sections, sums, pipe: P }), up = T.filter((t) => t.state !== 'soon'), shown = more ? T : up.slice(0, 4);
  setText('hqTeamN', bot ? 'last run ' + Q.agoWord(bot.made, Date.now()) : '');
  $('hqTeam').replaceChildren(...shown.map((t) => h('li', { 'data-state': t.state }, h('div', {}, h('b', {}, t.title, h('span', { text: Q.STATE_WORD[t.state] })), h('small', { text: t.line })),
    t.state === 'soon' ? null : h('button', { type: 'button', class: 'btn', 'aria-label': `Copy a job for the ${t.title}`, text: 'Copy a job', on: () => copyJob(t) }))));
  const b = $('hqTeamAll'); b.hidden = more || T.length <= shown.length; b.textContent = `Show all ${T.length}`;
}
async function copyJob(t) {
  try { await navigator.clipboard.writeText(t.ask); toast('Copied. Paste it to Claude: \u201c' + t.ask + '\u201d'); } catch (_) { toast('Say this to Claude: \u201c' + t.ask + '\u201d'); }
}
function drawWeek() {
  const wk = Q.isoWeek(new Date()), st = get(Q.WEEK_KEY) || {}, ticks = st.w === wk && st.done && typeof st.done === 'object' ? st.done : {}, dow = new Date().getDay(), rows = [...document.querySelectorAll('#hqWeek li[data-day]')];
  const count = () => setText('hqWeekCount', `${Object.values(ticks).filter(Boolean).length} of ${rows.length} done`);
  for (const li of rows) {
    const day = +li.getAttribute('data-day'), box = li.querySelector('input');
    li.classList.toggle('today', day === dow || (dow === 0 && day === 6)); box.checked = !!ticks[day]; li.classList.toggle('done', box.checked);
    box.onchange = () => { ticks[day] = box.checked ? 1 : 0; li.classList.toggle('done', box.checked); put(Q.WEEK_KEY, { w: wk, done: ticks }); count(); };
  }
  count();
}

// ---------------------------------------------------------------------------------------------- the frame
let gone = 0;
function toast(text, undo) {
  const t = $('hqToast'); t.firstElementChild.textContent = text; t.hidden = false; const b = t.lastElementChild; b.hidden = !undo; b.onclick = () => { t.hidden = true; if (undo) undo(); };
  clearTimeout(gone); gone = setTimeout(() => { t.hidden = true; }, 7000);
}
function paint() {
  const dec = (get('agency.bot.v1') || {}).decisions, calls = get('agency.bot.calls');
  if (bot || Object.keys(deals.deals).length) { const f = Q.follow(deals, bot, dec, calls, data, today()); if (JSON.stringify(f) !== JSON.stringify(deals)) { for (const [id, d] of Object.entries(f.deals)) if (d.auto === true) note(Q.logFor(id, deals.deals[id] ? deals.deals[id].stage : 'call', d.stage, false, today())); deals = f; put(Q.DEALS_KEY, deals); } }
  { const f = Q.followLeads(deals, get('agency.leads.status.v1'), top, data, today()); if (JSON.stringify(f) !== JSON.stringify(deals)) { for (const [id, d] of Object.entries(f.deals)) if (d.auto === 'lead') note(Q.logFor(id, deals.deals[id] ? deals.deals[id].stage : 'call', d.stage, false, today())); deals = f; put(Q.DEALS_KEY, deals); } }
  P = Q.pipeline({ bot, decisions: dec, deals, offers: get('agency.offers.v1'), data, desk: Q.normDesk(get('agency.clients.v1'), deskBook), close: Q.normClose(get('agency.close.v1'), data) }); M = Q.money(P, today());
  drawStreet(); drawMoves(); drawPipe(); drawPlan(); drawTeam();
  H.last = { goal: Q.GOAL, mrr: M.mrr, pipe: P, money: M };
}
function bind() {
  $('hqPace').addEventListener('input', () => { pick.pace = +$('hqPace').value; drawPlan(); });
  $('hqPace').addEventListener('change', () => put(Q.PICK_KEY, pick));
  $('hqTeamAll').addEventListener('click', () => { more = true; drawTeam(); const li = $('hqTeam').children[4]; const f = li && li.querySelector('button'); if (f) f.focus({ preventScroll: true }); });
  const f = $('hqAddForm'); f.elements.stage.append(...Q.STAGES.filter((s) => Q.OWN_STAGES.includes(s.id)).map((s) => h('option', { value: s.id, text: s.label }))); f.elements.pkg.append(...data.packages.map((p) => h('option', { value: p.id, text: `${p.name}: ${Q.usd(p.setup)} + ${Q.usd(p.monthly)} a month` })));
  f.addEventListener('submit', (e) => {
    e.preventDefault(); const x = f.elements, p = Q.pkg(data, x.pkg.value), name = Q.str(x.name.value, 80); if (!name) { x.name.focus(); return; }
    const id = 'you-' + Date.now().toString(36); openDeal = id;
    change(id, { name, town: x.town.value, stage: x.stage.value, pkg: p ? p.id : '', setup: p ? p.setup : 0, monthly: p ? p.monthly : 0, next: x.next.value }, `${name} is in your pipeline.`); f.reset(); $('hqAdd').open = false; showDeal(id);
  });
  $('hqSave').addEventListener('click', () => {
    const n = Object.keys(deals.deals).length; if (!n) { toast('Nothing to save yet. Add a shop first.'); return; }
    const u = URL.createObjectURL(new Blob([Q.copyOf(deals, today())], { type: 'application/json' })), a = h('a', { href: u, download: `agency-pipeline-${today()}.json` }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 4000); toast(`Saved a copy of ${Q.plural(n, 'shop')}.`);
  });
  $('hqLoad').addEventListener('change', async (e) => {
    const file = e.target.files[0]; e.target.value = ''; if (!file) return;
    const r = Q.parseCopy(await file.text().catch(() => '')); if (!r.ok) { toast(r.error); return; }
    const before = deals; deals = { v: 1, deals: { ...deals.deals, ...r.state.deals } }; put(Q.DEALS_KEY, deals); paint(); toast(`${Q.plural(r.n, 'shop')} brought back.`, () => { deals = before; put(Q.DEALS_KEY, deals); paint(); });
  });
  $('hqLineCopy').addEventListener('click', async () => { const t = $('hqLine').textContent; try { await navigator.clipboard.writeText(t); toast('Copied. Paste it on the PC, next to your intake.json.'); } catch (_) { const r = document.createRange(); r.selectNodeContents($('hqLine')); const s = getSelection(); s.removeAllRanges(); s.addRange(r); toast('Copy is blocked here. The line is marked: press and hold it.'); } });
  // the lead list's long lists start short; a link into a folded part opens it first
  for (const b of document.querySelectorAll('.hq-all[data-for]')) {
    const box = $(b.getAttribute('data-for')), see = () => { b.hidden = !box.classList.contains('hq-short') || box.children.length <= 5; };
    b.addEventListener('click', () => { box.classList.remove('hq-short'); b.hidden = true; }); new MutationObserver(see).observe(box, { childList: true }); see();
  }
  document.addEventListener('click', (e) => { const a = e.target.closest ? e.target.closest('a[href^="#"]') : null, t = a && $(a.getAttribute('href').slice(1)); for (let x = t; x; x = x.parentElement) if (x.tagName === 'DETAILS') x.open = true; });
  window.addEventListener('storage', (e) => { if (/^agency\./.test(e.key || '')) { deals = Q.normDeals(get(Q.DEALS_KEY)); paint(); } });
  window.addEventListener('pageshow', (e) => { if (e.persisted) { deals = Q.normDeals(get(Q.DEALS_KEY)); paint(); } });   // back from the Agency tab: his new yeses are here
}
async function boot() {
  const [a, b, c, e] = await Promise.all([getJSON('./sections.json'), getJSON('./hq_data.json'), getJSON('../renaissance/agency_bot.json'), getJSON('./portal/book.json')]); deskBook = e;
  sections = Q.normSections(a); data = Q.normData(b); bot = Q.normBot(c); deals = Q.normDeals(get(Q.DEALS_KEY)); log = Q.normLog(get(Q.LOG_KEY));
  const pk = get(Q.PICK_KEY) || {}; pick = { pkg: data.packages.some((p) => p.id === pk.pkg) ? pk.pkg : (data.packages.find((p) => p.id === 'callengine') || data.packages[0] || {}).id || '', pace: Math.min(10, Math.max(1, Math.round(Q.num(pk.pace) || 3))) };
  const rows = sections.flatMap((g) => g.rows);
  for (const r of rows) { const s = Q.normSummary(get('agency.' + r.id + '.summary')); if (s) sums[r.id] = s; }
  $('hq').classList.toggle('no-prices', !data.packages.length);
  bind(); drawWeek(); paint(); drawSections(); H.ready = true;
  try { if (window.OLYMPUS && OLYMPUS.ready) OLYMPUS.ready(); } catch (_) { /* the opening screen leaves by itself */ }   // the HQ never waits for the practice list
  await Promise.all(rows.filter((r) => r.live && r.summary && !sums[r.id]).map(async (r) => { const s = Q.normSummary(await getJSON('./' + r.href + 'summary.json')); if (s) sums[r.id] = s; }));
  const t100 = Q.findSection(sections, 'top100');   // his marks on the Leads pages carry no name: read the published list only when one is new
  if (t100 && t100.live && Q.wantsNames(get('agency.leads.status.v1'), deals)) { top = await getJSON('./leads/top100.json'); if (top) paint(); }
  drawSections(); drawTeam(); H.full = true;
}
boot();
