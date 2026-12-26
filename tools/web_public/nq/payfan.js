// PAYOUT FAN CHART (team-payfan 2026-11-28). ES module for accounts.html: one card per account with a 10 / 50 / 90 % fan of $ profit over the
// next 60 sessions from today's real balance, the first-payout line, its median date and the blow-up chance. Data = payfan.json, built in the
// cloud by tools/payfan_build.py (the account's own strategy books + live sizing + MFFU rules, 600 paths of the 2026 market). Read only.
// Pure + window-free for the node test (tests/test_payfan.py): money, nice, scale, chart, card, cards; mount() is the only DOM part.
const num = (v) => (v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v);
export const usd = (v) => { const n = num(v); return n === null ? '-' : (n < 0 ? '-$' : '$') + Math.abs(Math.round(n)).toLocaleString('en-US'); };
const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
/** 2026-12-23 -> "Dec 23" (UTC, no time zone drift) */
export function nice(d) {
  const t = Date.parse((d || '') + 'T12:00:00Z');
  return isNaN(t) ? '' : new Date(t).toLocaleDateString('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric' });
}
const W = 358, HT = 188, L = 54, R = 8, T = 10, B = 24;
/** y scale over the fan and the lines: { lo, hi, y(v), x(i, n) } */
export function scale(acct, n) {
  const f = acct.fan || {}, ln = acct.lines || {};
  const vs = [].concat(f.p10 || [], f.p90 || [], f.p50 || [], [ln.first_min, ln.first_max, ln.pass, ln.floor].filter((v) => num(v) !== null));
  let lo = Math.min.apply(null, vs.concat([0])), hi = Math.max.apply(null, vs.concat([0]));
  const pad = (hi - lo) * 0.06 || 50;
  lo -= pad; hi += pad;
  return { lo, hi, y: (v) => +(T + (1 - (v - lo) / (hi - lo)) * (HT - T - B)).toFixed(1), x: (i) => +(L + (i / Math.max(1, n - 1)) * (W - L - R)).toFixed(1) };
}
const path = (a, s) => a.map((v, i) => (i ? 'L' : 'M') + s.x(i) + ' ' + s.y(v)).join('');
// find-site-payfan 2026-12-02: the cards are small node trees { t: tag, a: attrs, c: children | string } drawn on the page with
// createElement / createElementNS + textContent (never HTML strings); html() serializes the same tree (escaped) for the node test only.
const N = (t, a, ...c) => ({ t, a: a || {}, c: c.flat().filter((x) => x !== null && x !== undefined && x !== '') });
const SVG_TAGS = new Set(['svg', 'line', 'text', 'path']);
/** the node tree as escaped HTML text (tests/test_payfan.py) */
export function html(n) {
  if (n === null || n === undefined) return '';
  if (typeof n !== 'object') return esc(n);
  if (Array.isArray(n)) return n.map(html).join('');
  const at = Object.keys(n.a).map((k) => ` ${k}="${esc(n.a[k])}"`).join('');
  return `<${n.t}${at}>${n.c.map(html).join('')}</${n.t}>`;
}
/** the node tree as DOM nodes (text only through text nodes) */
export function dom(doc, n) {
  if (n === null || n === undefined) return doc.createTextNode('');
  if (typeof n !== 'object') return doc.createTextNode(String(n));
  if (Array.isArray(n)) { const f = doc.createDocumentFragment(); n.forEach((x) => f.appendChild(dom(doc, x))); return f; }
  const e = SVG_TAGS.has(n.t) ? doc.createElementNS('http://www.w3.org/2000/svg', n.t) : doc.createElement(n.t);
  for (const k of Object.keys(n.a)) e.setAttribute(k, String(n.a[k]));
  n.c.forEach((x) => e.appendChild(dom(doc, x)));
  return e;
}
/** the SVG of one account (390 px first: viewBox = 358 wide, so the 12 px labels stay 12 px); null without a fan */
export function chartNode(acct, dates) {
  const f = acct.fan || {}, p50 = f.p50 || [], n = p50.length;
  if (!n) return null;
  const s = scale(acct, n), ln = acct.lines || {}, g = [];
  // find-site-payfanlabel 2026-12-02: the label sits above its line, or BELOW it when the other line's label would be closer than 15 px
  // (ATLAS: 'full ask $2,100' printed over 'first payout $1,350')
  const hline = (v, cls, label, below) => num(v) === null ? [] : [N('line', { class: `pf-l ${cls}`, x1: L, x2: W - R, y1: s.y(v), y2: s.y(v) }), N('text', { class: `pf-t ${cls}`, x: L + 3, y: below ? s.y(v) + 13 : s.y(v) - 4 }, label)];
  const near = (a, b) => num(a) !== null && num(b) !== null && Math.abs(s.y(a) - s.y(b)) < 15;
  const step = (s.hi - s.lo) > 3000 ? 1000 : (s.hi - s.lo) > 1200 ? 500 : 250;
  for (let v = Math.ceil(s.lo / step) * step; v <= s.hi; v += step) g.push(N('line', { class: 'pf-g', x1: L, x2: W - R, y1: s.y(v), y2: s.y(v) }), N('text', { class: 'pf-a', x: L - 5, y: s.y(v) + 4, 'text-anchor': 'end' }, usd(v)));
  const band = path(f.p90 || [], s) + (f.p10 || []).map((v, i, a) => 'L' + s.x(a.length - 1 - i) + ' ' + s.y(a[a.length - 1 - i])).join('') + 'Z';
  const lab = [0, Math.floor((n - 1) / 2), n - 1].map((i, k) => N('text', { class: 'pf-a', x: s.x(i), y: HT - 6, 'text-anchor': k === 0 ? 'start' : k === 2 ? 'end' : 'middle' }, nice(dates[i])));
  const m = num(acct.first_median_session), mk = m ? N('line', { class: 'pf-m', x1: s.x(m - 1), x2: s.x(m - 1), y1: T, y2: HT - B }) : null;
  const lines = acct.stage === 'eval'
    ? [...hline(ln.pass, 'ok', 'pass ' + usd(ln.pass)), ...hline(ln.floor, 'bad', 'blown ' + usd(ln.floor), near(ln.pass, ln.floor))]
    : [...hline(ln.first_max, 'ok', 'full ask ' + usd(ln.first_max)), ...hline(ln.first_min, 'gold', 'first payout ' + usd(ln.first_min), near(ln.first_max, ln.first_min))];
  return N('svg', { class: 'pf-svg', viewBox: `0 0 ${W} ${HT}`, role: 'img', 'aria-label': `${acct.name || ''} profit fan, 10 50 90 percent, next ${n} sessions` },
    g, N('path', { class: 'pf-band', d: band }), lines, mk, N('path', { class: 'pf-med', d: path(p50, s) }), lab);
}
export function chart(acct, dates) { return html(chartNode(acct, dates)); }
const when = (sess, d) => (sess ? [nice(d) + ' ', N('small', null, `(session ${Math.round(sess)})`)] : 'not in 60 sessions');
/** one card's node tree: the headline date first, then the chart, then a few plain numbers */
export function cardNode(name, a, dates) {
  const ev = a.stage === 'eval', blow = num(a.blowup_pct);
  const head = ev ? `Pass ${nice(a.pass_median_session_date)}, first payout ${nice(a.first_median_session_date) || 'later'}` : `First payout about ${nice(a.line_min_median_session_date) || 'later'}`;
  const rows = ev
    ? [['Chance to pass in 60 sessions', (a.p_pass_by_end ?? '-') + '%'], ['Pass, the typical day', when(a.pass_median_session, a.pass_median_session_date)],
       ['First payout, the typical day', when(a.first_median_session, a.first_median_session_date)], ['First payout, the middle half', a.first_p25_session_date ? nice(a.first_p25_session_date) + ' to ' + nice(a.first_p75_session_date) : '-'],
       ['Chance of a first payout in 60 sessions', (a.p_first_by_end ?? '-') + '%']]
    : [['First payout line', usd(a.lines && a.lines.first_min) + ' of profit, typical day ' + nice(a.line_min_median_session_date)],
       ['Full ask ' + usd(a.lines && a.lines.first_max), 'typical day ' + nice(a.first_median_session_date)],
       ['Middle half of paths', a.first_p25_session_date ? nice(a.first_p25_session_date) + ' to ' + nice(a.first_p75_session_date) : '-'],
       ['Chance of a payout in 60 sessions', (a.p_line_min_by_end ?? a.p_first_by_end ?? '-') + '%']];
  if (blow !== null) rows.push(['Chance the account blows up', blow + '%']);   // null: this small model never lost it, which is not the same as 0%
  return N('article', { class: 'pf-card', 'data-stage': a.stage == null ? '' : a.stage },
    N('div', { class: 'pf-row' }, N('h3', { class: 'pf-name' }, name), blow === null ? null : N('span', { class: `pf-badge ${blow > 10 ? 'bad' : blow > 3 ? 'warn' : 'ok'}` }, `blow-up ${blow}%`)),
    N('p', { class: 'pf-head' }, head), N('p', { class: 'pf-sub' }, `From ${usd(a.start_profit)}${/PC post (\d{4}-\d\d-\d\d)/.test(a.note || '') ? ' on ' + nice(RegExp.$1) : ' today'}. ${String(a.note || '').replace(/ \(PC post [\d-]+\)/, '')}`), chartNode({ ...a, name }, dates),
    N('p', { class: 'pf-key' }, N('i', { class: 'k1' }), 'middle 8 of 10 paths ', N('i', { class: 'k2' }), 'the typical path'),
    N('dl', { class: 'pf-dl' }, rows.map((r) => [N('dt', null, r[0]), N('dd', null, r[1])])));
}
export function card(name, a, dates) { return html(cardNode(name, a, dates)); }
/** the whole section's node trees ([] without data) */
export function cardsNodes(data) {
  if (!data || !data.accounts) return [];
  const d = data.dates || [];
  return [N('h2', { class: 'pf-h' }, 'Payout fan: the next 60 sessions'),
    N('p', { class: 'pf-lab' }, `2026-like market. ${data.n} replays of the 2026 sessions with each account's own bot, its real balance on ${nice(data.asof)} and MFFU's rules. An estimate, not a promise.`),
    ...Object.keys(data.accounts).map((k) => cardNode(k, data.accounts[k], d)),
    N('p', { class: 'pf-lab' }, `Fan = profit on the account plus payouts already taken. Built ${nice(String(data.built).slice(0, 10))}. Read only.`)];
}
/** 12-26: while the owner's pause runs (renaissance/trading_state.json) no fan: it runs the old sizes and the paused LIT, so it read far above the tested odds on Goals */
export function heldUntil(ts, day) {
  const p = ts && ts.pause; return p && /^\d{4}-\d\d-\d\d$/.test(p.until || '') && day >= p.from && day < p.until ? p.until : '';
}
export function heldNodes(until) {
  return [N('h2', { class: 'pf-h' }, 'Payout fan'), N('p', { class: 'pf-lab' }, `On hold until ${nice(until)}: trading is off (your call), so there is no date to show. `, N('a', { href: '../business/goals.html' }, 'The tested odds are on Goals'))];
}
export function cards(data) { return html(cardsNodes(data)); }
export async function mount(doc = document, fetcher = fetch) {
  const host = doc.getElementById('roiCard') || doc.getElementById('biz');
  if (!host || doc.getElementById('payfan')) return false;
  const sec = doc.createElement('section');
  sec.id = 'payfan'; sec.className = 'pf'; sec.setAttribute('aria-label', 'Payout fan chart per account');
  host.parentNode.insertBefore(sec, host);
  const day = new Date().toLocaleDateString('en-CA', { timeZone: 'America/New_York' });
  let held = ''; try { const h = await fetcher('../renaissance/trading_state.json', { cache: 'no-cache' }); held = heldUntil(h.ok ? await h.json() : null, day); } catch (_) { /* no file: no pause known */ }
  if (held) { sec.appendChild(dom(doc, heldNodes(held))); return true; }
  try { const r = await fetcher('payfan.json', { cache: 'no-cache' }); const nodes = cardsNodes(await r.json()); sec.textContent = ''; sec.appendChild(dom(doc, nodes)); if (!nodes.length) sec.hidden = true; } catch (e) { sec.hidden = true; }
  return true;
}
if (typeof document !== 'undefined') mount();
