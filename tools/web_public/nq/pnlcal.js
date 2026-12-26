// P&L calendar for nq/accounts.html (team-pnlcal 2026-11-28). Real money only: the PC post's ext "at" trades
// ([entry_t, exit_t, dir, qty, entry, stop, target, exit_kind, usd, r], oldest first) per account; names from the post's mf rows.
// Backtest / paper rows are never read. A day = the CME session day of the exit (ET + 6 h). Keep-alive = 1 contract held <= 10 min.
// Pure core (node-tested): cmeDay, collect, monthGrid, stats. The DOM part uses textContent / createElement only; sends nothing.
const isObj = (x) => x !== null && typeof x === 'object' && !Array.isArray(x);
const okN = (x) => typeof x === 'number' && Number.isFinite(x);
const etFmt = (() => { try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }); } catch (_) { return null; } })();
export const cmeDay = (t) => { const d = new Date((t + 6 * 3600) * 1000); return etFmt ? etFmt.format(d) : d.toISOString().slice(0, 10); };
const PAPER = /blitz|acct_c|cloud|paper|backtest/i;

/** { id, name, days: Map(day -> { usd, n, ka, trades: [] }) } per real account, from lite.at + lite.mf */
export function collect(lite) {
  const at = isObj(lite) && isObj(lite.at) && Array.isArray(lite.at.a) ? lite.at.a : [];
  const mf = isObj(lite) && isObj(lite.mf) && Array.isArray(lite.mf.a) ? lite.mf.a : [];
  const out = [];
  for (const a of at) {
    if (!isObj(a) || !a.id || PAPER.test(String(a.id))) continue;
    const m = mf.find((r) => isObj(r) && String(r.id) === String(a.id));
    const days = new Map();
    for (const r of Array.isArray(a.tr) ? a.tr : []) {
      if (!Array.isArray(r) || !okN(+r[0]) || r[1] == null || !okN(+r[1]) || !okN(r[8])) continue;   // open or unpriced trades are not P&L yet
      const d = cmeDay(+r[1]);
      const row = days.get(d) || { usd: 0, n: 0, ka: 0, trades: [] };
      const ka = +r[3] === 1 && +r[1] - +r[0] <= 600;
      row.usd = Math.round((row.usd + r[8]) * 100) / 100; row.n++; if (ka) row.ka++;
      row.trades.push({ t0: +r[0], t1: +r[1], dir: +r[2] === -1 ? 'SHORT' : 'LONG', qty: r[3], entry: r[4], exit: r[7] || '', usd: r[8], r: okN(r[9]) ? r[9] : null, ka });
      days.set(d, row);
    }
    if (days.size) out.push({ id: String(a.id), name: String((m && m.nm) || (a.id === 'atlas' ? 'ATLAS' : a.id)).slice(0, 28), days });
  }
  return out;
}
/** the published history (../trading/trades.json, rows src "live" = real MFFU fills) in collect()'s shape, laid under the PC post's own
 *  rows: a PC that is off sends none, and the calendar then said "no closed real trades" with 36 on file. A day the post has wins. */
const HIST = { z50k: 'mffu50k_eval', z25k2: 'b25k_2', atlas25f: 'atlas', rapid25: 'rapid', rapid2: 'rapid2' };
export function withHistory(accts, file) {
  const out = accts.map((a) => ({ ...a, days: new Map(a.days) })), had = new Map(accts.map((a) => [a.id, new Set(a.days.keys())]));
  for (const r of isObj(file) && Array.isArray(file.trades) ? file.trades : []) {
    if (!isObj(r) || r.src !== 'live' || !HIST[r.ak] || !okN(r.t) || !okN(r.xt) || !okN(r.usd) || PAPER.test(String(r.bot))) continue;
    const id = HIST[r.ak], d = cmeDay(r.xt); if (had.has(id) && had.get(id).has(d)) continue;
    let a = out.find((x) => x.id === id); if (!a) { a = { id, name: String(r.an || id).slice(0, 28), days: new Map() }; out.push(a); }
    const row = a.days.get(d) || { usd: 0, n: 0, ka: 0, trades: [] };
    row.usd = Math.round((row.usd + r.usd) * 100) / 100; row.n++;
    row.trades.push({ t0: r.t, t1: r.xt, dir: r.side === 'SHORT' ? 'SHORT' : 'LONG', qty: r.q, entry: r.e, exit: r.k || '', usd: r.usd, r: okN(r.r) ? r.r : null, ka: false });
    a.days.set(d, row);
  }
  return out;
}
/** the file's own caveat (money.by_account.unlisted): some fills never reached it, and the balance is the truth. '' = nothing missing */
export function fileGap(file) {
  const B = file && file.money && file.money.by_account, d = (v) => (v < 0 ? '-$' : '+$') + Math.abs(Math.round(v)).toLocaleString('en-US');
  const L = Object.values(B || {}).filter((m) => m && typeof m.unlisted === 'number' && Math.abs(m.unlisted) >= 50 && typeof m.pc_usd === 'number' && m.pc_t);
  if (!L.length) return '';
  const day = new Date(Math.max(...L.map((m) => m.pc_t)) * 1000).toLocaleDateString('en-US', { timeZone: 'America/New_York', month: 'short', day: 'numeric' });
  return `Some fills never reached this list, so its totals can be off; the balances are the truth. By balance on ${day}: ${L.map((m) => `${m.name} ${d(m.pc_usd)} (this list ${d(m.usd)})`).join(', ')}.`;
}
export function allDays(accts) {
  const days = new Map();
  for (const a of accts) for (const [d, v] of a.days) {
    const r = days.get(d) || { usd: 0, n: 0, ka: 0, trades: [] };
    r.usd = Math.round((r.usd + v.usd) * 100) / 100; r.n += v.n; r.ka += v.ka; r.trades = r.trades.concat(v.trades); days.set(d, r);
  }
  return days;
}
/** weeks of 7 cells (Mon first) for "YYYY-MM": cell = { day, inMonth, v } */
export function monthGrid(ym, days) {
  const [y, m] = ym.split('-').map(Number), first = new Date(Date.UTC(y, m - 1, 1, 12)), last = new Date(Date.UTC(y, m, 0, 12));
  const lead = (first.getUTCDay() + 6) % 7, weeks = [];
  let cur = new Date(first.getTime() - lead * 86400000);
  while (cur <= last || weeks.length === 0 || weeks[weeks.length - 1].length % 7) {
    if (!weeks.length || weeks[weeks.length - 1].length === 7) weeks.push([]);
    const day = cur.toISOString().slice(0, 10);
    weeks[weeks.length - 1].push({ day, dom: cur.getUTCDate(), inMonth: cur.getUTCMonth() === m - 1, v: days.get(day) || null });
    cur = new Date(cur.getTime() + 86400000);
  }
  return weeks;
}
/** month total, win days, best / worst day, the current streak (counted over every traded day up to the newest, not just the month) */
export function stats(ym, days) {
  const mine = [...days.entries()].filter(([d, v]) => d.startsWith(ym) && v.n > 0 && !(v.ka === v.n && v.usd === 0)).sort((a, b) => (a[0] < b[0] ? -1 : 1));
  const total = Math.round(mine.reduce((s, [, v]) => s + v.usd, 0) * 100) / 100;
  const win = mine.filter(([, v]) => v.usd > 0).length, loss = mine.filter(([, v]) => v.usd < 0).length;
  let best = null, worst = null;
  for (const [d, v] of mine) { if (!best || v.usd > best.usd) best = { day: d, usd: v.usd }; if (!worst || v.usd < worst.usd) worst = { day: d, usd: v.usd }; }
  const all = [...days.entries()].filter(([, v]) => v.usd !== 0).sort((a, b) => (a[0] < b[0] ? -1 : 1));
  let streak = 0, kind = '';
  for (let i = all.length - 1; i >= 0; i--) { const k = all[i][1].usd > 0 ? 'W' : 'L'; if (!kind) kind = k; if (k !== kind) break; streak++; }
  return { total, days: mine.length, win, loss, best, worst, streak, kind };
}
export const usd = (v) => (v < 0 ? '-$' : '$') + Math.abs(Math.round(v)).toLocaleString('en-US');
const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const hhmm = (t) => { try { return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).format(new Date(t * 1000)); } catch (_) { return ''; } };

// ------------------------------------------------------------------ DOM
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const S = { sel: 'all', ym: null, day: null, accts: [], file: null };

function render(root) {
  root.textContent = '';
  const accts = S.accts;
  if (!accts.length) { root.append(el('h2', 'pc-h', 'P&L calendar'), el('p', 'pc-empty', S.file === null ? 'Reading the trades on file…' : 'No closed real trade on file yet. Days fill in after the first one.')); return; }
  const picks = [{ id: 'all', name: 'All accounts' }].concat(accts.map((a) => ({ id: a.id, name: a.name })));
  if (!picks.some((p) => p.id === S.sel)) S.sel = 'all';
  const days = S.sel === 'all' ? allDays(accts) : accts.find((a) => a.id === S.sel).days;
  const newest = [...days.keys()].sort().pop() || cmeDay(Date.now() / 1000);
  if (!S.ym) S.ym = newest.slice(0, 7);
  const [y, m] = S.ym.split('-').map(Number), shift = (n) => { const d = new Date(Date.UTC(y, m - 1 + n, 1)); S.ym = d.toISOString().slice(0, 7); S.day = null; render(root); };

  root.append(el('h2', 'pc-h', 'P&L calendar'));
  const tabs = el('div', 'pc-tabs'); tabs.setAttribute('role', 'tablist');
  for (const p of picks) { const b = el('button', 'pc-tab' + (p.id === S.sel ? ' on' : ''), p.name); b.type = 'button'; b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', String(p.id === S.sel)); b.onclick = () => { S.sel = p.id; S.day = null; render(root); }; tabs.append(b); }
  root.append(tabs);

  const nav = el('div', 'pc-nav'), prev = el('button', 'pc-arrow', '‹'), next = el('button', 'pc-arrow', '›');
  prev.type = next.type = 'button'; prev.setAttribute('aria-label', 'Previous month'); next.setAttribute('aria-label', 'Next month'); prev.onclick = () => shift(-1); next.onclick = () => shift(1);
  nav.append(prev, el('b', 'pc-mon', `${MON[m - 1]} ${y}`), next); root.append(nav);

  const st = stats(S.ym, days), box = el('div', 'pc-stats');
  const stat = (k, v, cls) => { const d = el('div', 'pc-st'); d.append(el('span', null, k), el('b', cls || '', v)); box.append(d); };
  stat('Month', usd(st.total), st.total > 0 ? 'up' : st.total < 0 ? 'dn' : '');
  stat('Win days', st.days ? `${st.win} of ${st.days}` : '–');
  stat('Best day', st.best ? `${usd(st.best.usd)} · ${st.best.day.slice(8)}` : '–', st.best && st.best.usd > 0 ? 'up' : '');
  stat('Worst day', st.worst ? `${usd(st.worst.usd)} · ${st.worst.day.slice(8)}` : '–', st.worst && st.worst.usd < 0 ? 'dn' : '');
  stat('Streak', st.streak ? `${st.streak} ${st.kind === 'W' ? 'green' : 'red'}` : '–', st.kind === 'W' ? 'up' : st.kind === 'L' ? 'dn' : '');
  root.append(box);

  const grid = el('div', 'pc-grid'); grid.setAttribute('role', 'grid');
  for (const w of ['M', 'T', 'W', 'T', 'F', 'S', 'S']) grid.append(el('div', 'pc-wd', w));
  for (const wk of monthGrid(S.ym, days)) for (const c of wk) {
    const v = c.v, real = v && !(v.ka === v.n && v.usd === 0);
    const b = el('button', 'pc-day' + (c.inMonth ? '' : ' out') + (v ? (v.usd > 0 ? ' up' : v.usd < 0 ? ' dn' : ' flat') : '') + (c.day === S.day ? ' sel' : ''));
    b.type = 'button'; b.disabled = !v; b.append(el('i', null, c.dom));
    if (v) { b.append(el('b', real && Math.abs(v.usd) >= 1000 ? 'long' : null, real ? usd(v.usd) : 'KA')); b.setAttribute('aria-label', `${c.day}: ${usd(v.usd)}, ${v.n} trade${v.n === 1 ? '' : 's'}${v.ka ? ', keep-alive' : ''}`); b.onclick = () => { S.day = S.day === c.day ? null : c.day; render(root); }; }
    grid.append(b);
  }
  root.append(grid);

  const v = S.day && days.get(S.day);
  if (v) {
    const box2 = el('div', 'pc-detail'); box2.append(el('h3', null, `${S.day} · ${usd(v.usd)} · ${v.n} trade${v.n === 1 ? '' : 's'}`));
    for (const t of v.trades.slice().sort((a, b) => a.t0 - b.t0)) {
      const r = el('div', 'pc-tr ' + (t.usd >= 0 ? 'up' : 'dn'));
      r.append(el('span', null, `${hhmm(t.t0)} ${t.dir} ×${t.qty}${t.ka ? ' · keep-alive' : ''}`), el('span', 'pc-x', `${t.exit || 'closed'}${t.r != null ? ` · ${t.r > 0 ? '+' : ''}${t.r.toFixed(1)}R` : ''}`), el('b', null, usd(t.usd)));
      box2.append(r);
    }
    root.append(box2);
  }
  root.append(el('p', 'pc-note', 'Real MFFU fills, by session day: the trades on file, plus the PC\'s newest. The 1-micro keep-alive trades are not on file. Backtests are never mixed in.'));
  const gap = fileGap(S.file); if (gap) root.append(el('p', 'pc-note', gap));
}

export function mount(root) {
  const pull = () => { try { const A = window.NQ_ACCOUNTS && window.NQ_ACCOUNTS.S, was = S.file; if (A && A.trades !== undefined) S.file = A.trades || false; const lite = (window.NQ_ACCOUNTS && window.NQ_ACCOUNTS.S && window.NQ_ACCOUNTS.S.lite) || (window.NQ_FEED && window.NQ_FEED.cached && window.NQ_FEED.cached()); const a = withHistory(collect(lite), S.file); const key = JSON.stringify(a.map((x) => [x.id, [...x.days]])); if (key !== S.key || was !== S.file) { S.key = key; S.accts = a; render(root); } } catch (_) { /* keeps the last screen */ } };
  pull(); render(root); addEventListener('nq-trades', pull); setInterval(pull, 15000);
  try { if (window.NQ_FEED && window.NQ_FEED.on) window.NQ_FEED.on(pull); } catch (_) { /* polling covers it */ }
}
if (typeof document !== 'undefined') { const r = document.getElementById('pnlcal'); if (r) mount(r); }
