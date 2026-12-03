// LEAK LEDGER card (e5-leakcard 2026-12-02): ./leaks.json (tools/leak_ledger.py, nightly) = the live trades vs the backtest of the same trades.
// view(j) is pure (node-tested): the week's line, this week's leaked / came-back / net, since live, the top 3 leaks. draw(box, v) uses textContent only.
// Minus = money leaked (the bot or a hand did worse than the backtest); plus = luck, never a plan. Read only: GET, sends nothing.
const num = (x) => (typeof x === 'number' && isFinite(x) ? x : null);
export function usd(x) {
  const v = num(x); if (v == null) return '—';
  const s = '$' + Math.round(Math.abs(v)).toLocaleString('en-US');
  return v < 0 ? '−' + s : v > 0 ? '+' + s : s;
}
const tone = (x) => (num(x) == null || Math.round(x) === 0 ? 'flat' : x < 0 ? 'bad' : 'good');
export function view(j) {
  if (!j || typeof j !== 'object' || Array.isArray(j)) return null;
  const sl = j.since_live && typeof j.since_live === 'object' ? j.since_live : {};
  const line = typeof j.line === 'string' ? j.line.slice(0, 280) : '';
  if (!line && num(sl.net) == null && num(j.week_net) == null) return null;
  const top = (Array.isArray(sl.top) ? sl.top : []).filter((t) => t && typeof t === 'object' && num(t.usd) != null).slice(0, 3)
    .map((t) => ({ what: String(t.bucket || 'other').slice(0, 40), day: /^\d{4}-\d{2}-\d{2}$/.test(t.day || '') ? t.day.slice(5) : '', usd: usd(t.usd) }));
  const week = /^\d{4}-\d{2}-\d{2}$/.test(j.week || '') ? j.week.slice(5) : '';
  return {
    line: line || 'No leak line this week.',
    tiles: [
      { k: week ? `Week of ${week}: leaked` : 'This week: leaked', v: usd(j.week_leaked), t: tone(j.week_leaked) },
      { k: 'Came the other way (luck)', v: usd(j.week_windfall), t: tone(j.week_windfall) },
      { k: 'Since live: net vs backtest', v: usd(sl.net), t: tone(sl.net) },
      { k: 'Since live: leaked', v: usd(sl.leaked), t: tone(sl.leaked) },
    ],
    top,
    made: typeof j.made === 'string' ? j.made.slice(0, 24) : '',
  };
}
function h(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; }
export function draw(box, v, pill, src) {
  if (!box) return;
  while (box.firstChild) box.removeChild(box.firstChild);
  if (!v) {
    box.appendChild(h('p', 'note', 'No leak ledger yet: it is built every night after the close.'));
    if (pill) { pill.textContent = 'Not yet'; pill.className = 'pill warn'; }
    return;
  }
  box.appendChild(h('p', 'lk-line', v.line));
  const g = h('div', 'lk-tiles');
  for (const t of v.tiles) { const d = h('div', 'lk-tile ' + t.t); d.appendChild(h('span', 'lk-k', t.k)); d.appendChild(h('b', 'lk-v', t.v)); g.appendChild(d); }
  box.appendChild(g);
  if (v.top.length) {
    box.appendChild(h('p', 'lk-sub', 'Biggest leaks since live'));
    const ol = h('ol', 'lk-top');
    for (const t of v.top) { const li = h('li'); li.appendChild(h('span', 'lk-what', `${t.what}${t.day ? ' · ' + t.day : ''}`)); li.appendChild(h('b', 'lk-usd', t.usd)); ol.appendChild(li); }
    box.appendChild(ol);
  }
  if (pill) { const net = v.tiles[2]; pill.textContent = net.v === '—' ? 'Since live' : net.v + ' net'; pill.className = 'pill' + (net.t === 'bad' ? ' warn' : ''); }
  if (src) src.textContent = `Live trades minus the backtest of the same trades, costs in. Minus = leaked; plus = luck, not a plan.${v.made ? ' Built ' + v.made + '.' : ''}`;
}
