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
/** the SVG of one account (390 px first: viewBox = 358 wide, so the 12 px labels stay 12 px) */
export function chart(acct, dates) {
  const f = acct.fan || {}, p50 = f.p50 || [], n = p50.length;
  if (!n) return '';
  const s = scale(acct, n), ln = acct.lines || {}, g = [];
  const hline = (v, cls, label) => num(v) === null ? '' : `<line class="pf-l ${cls}" x1="${L}" x2="${W - R}" y1="${s.y(v)}" y2="${s.y(v)}"/><text class="pf-t ${cls}" x="${L + 3}" y="${s.y(v) - 4}">${esc(label)}</text>`;
  const step = (s.hi - s.lo) > 3000 ? 1000 : (s.hi - s.lo) > 1200 ? 500 : 250;
  for (let v = Math.ceil(s.lo / step) * step; v <= s.hi; v += step) g.push(`<line class="pf-g" x1="${L}" x2="${W - R}" y1="${s.y(v)}" y2="${s.y(v)}"/><text class="pf-a" x="${L - 5}" y="${s.y(v) + 4}" text-anchor="end">${usd(v)}</text>`);
  const band = path(f.p90 || [], s) + (f.p10 || []).map((v, i, a) => 'L' + s.x(a.length - 1 - i) + ' ' + s.y(a[a.length - 1 - i])).join('') + 'Z';
  const lab = [0, Math.floor((n - 1) / 2), n - 1].map((i, k) => `<text class="pf-a" x="${s.x(i)}" y="${HT - 6}" text-anchor="${k === 0 ? 'start' : k === 2 ? 'end' : 'middle'}">${esc(nice(dates[i]))}</text>`).join('');
  const m = num(acct.first_median_session), mk = m ? `<line class="pf-m" x1="${s.x(m - 1)}" x2="${s.x(m - 1)}" y1="${T}" y2="${HT - B}"/>` : '';
  const lines = acct.stage === 'eval'
    ? hline(ln.pass, 'ok', 'pass ' + usd(ln.pass)) + hline(ln.floor, 'bad', 'blown ' + usd(ln.floor))
    : hline(ln.first_max, 'ok', 'full ask ' + usd(ln.first_max)) + hline(ln.first_min, 'gold', 'first payout ' + usd(ln.first_min));
  return `<svg class="pf-svg" viewBox="0 0 ${W} ${HT}" role="img" aria-label="${esc(acct.name || '')} profit fan, 10 50 90 percent, next ${n} sessions">${g.join('')}<path class="pf-band" d="${band}"/>${lines}${mk}<path class="pf-med" d="${path(p50, s)}"/>${lab}</svg>`;
}
const when = (sess, d) => (sess ? `${nice(d)} <small>(session ${Math.round(sess)})</small>` : 'not in 60 sessions');
/** one card: the headline date first, then the chart, then a few plain numbers */
export function card(name, a, dates) {
  const ev = a.stage === 'eval', blow = num(a.blowup_pct);
  const head = ev ? `Pass ${nice(a.pass_median_session_date)}, first payout ${nice(a.first_median_session_date) || 'later'}` : `First payout about ${nice(a.first_median_session_date) || 'later'}`;
  const rows = ev
    ? [['Chance to pass in 60 sessions', (a.p_pass_by_end ?? '-') + '%'], ['Pass, the typical day', when(a.pass_median_session, a.pass_median_session_date)],
       ['First payout, the typical day', when(a.first_median_session, a.first_median_session_date)], ['First payout, the middle half', a.first_p25_session_date ? nice(a.first_p25_session_date) + ' to ' + nice(a.first_p75_session_date) : '-'],
       ['Chance of a first payout in 60 sessions', (a.p_first_by_end ?? '-') + '%']]
    : [['First payout line', usd(a.lines && a.lines.first_min) + ' of profit, typical day ' + nice(a.line_min_median_session_date)],
       ['Full ask ' + usd(a.lines && a.lines.first_max), 'typical day ' + nice(a.first_median_session_date)],
       ['Middle half of paths', a.first_p25_session_date ? nice(a.first_p25_session_date) + ' to ' + nice(a.first_p75_session_date) : '-'],
       ['Chance of a payout in 60 sessions', (a.p_first_by_end ?? '-') + '%']];
  rows.push(['Chance the account blows up', (blow === null ? '-' : blow) + '%']);
  return `<article class="pf-card" data-stage="${esc(a.stage)}"><div class="pf-row"><h3 class="pf-name">${esc(name)}</h3><span class="pf-badge ${blow > 10 ? 'bad' : blow > 3 ? 'warn' : 'ok'}">blow-up ${blow === null ? '-' : blow}%</span></div>`
    + `<p class="pf-head">${esc(head)}</p><p class="pf-sub">From ${usd(a.start_profit)} today. ${esc(a.note || '')}</p>${chart({ ...a, name }, dates)}`
    + `<p class="pf-key"><i class="k1"></i>middle 8 of 10 paths <i class="k2"></i>the typical path</p>`
    + `<dl class="pf-dl">${rows.map((r) => `<dt>${esc(r[0])}</dt><dd>${r[1].indexOf('<') >= 0 ? r[1] : esc(r[1])}</dd>`).join('')}</dl></article>`;
}
export function cards(data) {
  if (!data || !data.accounts) return '';
  const d = data.dates || [];
  return `<h2 class="pf-h">Payout fan: the next 60 sessions</h2><p class="pf-lab">2026-like market. ${esc(data.n)} replays of the 2026 sessions with each account's own bot, today's real balance (as of ${esc(nice(data.asof))}) and MFFU's rules. An estimate, not a promise.</p>`
    + Object.keys(data.accounts).map((k) => card(k, data.accounts[k], d)).join('')
    + `<p class="pf-lab">Fan = profit on the account plus payouts already taken. Built ${esc(data.built)}. Read only.</p>`;
}
export async function mount(doc = document, fetcher = fetch) {
  const host = doc.getElementById('roiCard') || doc.getElementById('biz');
  if (!host || doc.getElementById('payfan')) return false;
  const sec = doc.createElement('section');
  sec.id = 'payfan'; sec.className = 'pf'; sec.setAttribute('aria-label', 'Payout fan chart per account');
  host.parentNode.insertBefore(sec, host);
  try { const r = await fetcher('payfan.json', { cache: 'no-cache' }); sec.innerHTML = cards(await r.json()); } catch (e) { sec.hidden = true; }
  return true;
}
if (typeof document !== 'undefined') mount();
