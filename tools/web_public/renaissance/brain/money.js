// His trades as money (owner 2026-12-30, "Add all of those"): every trade note already holds its result in its one line, "-$516 · -1.07R · STOP · backtest · ATLAS · 2026-01-07 · 2026-W02".
// Only with his own vault open (D.mine): the public notes never get here. Real, paper and backtest are never added together without saying so. Nothing here writes or sends.
export const KINDS = ['', 'backtest', 'paper', 'live'], SAID = ['', 'Backtest', 'Paper', 'Real'];
const DAY = 864e5, at = (d) => Date.parse(d + 'T12:00:00Z') / DAY | 0, iso = (n) => new Date(n * DAY + DAY / 2).toISOString().slice(0, 10);
/** -> null, or { kind: Uint8Array (0 no trade, 1 backtest, 2 paper, 3 real), cash: dollars, bot: name[], big: 0..1 how big for his trades, list: every trade } */
export function ledger(D) {
  if (!D.mine) return null; const kind = new Uint8Array(D.N), cash = new Float32Array(D.N), bot = new Array(D.N).fill(''), list = [];
  for (let i = 0; i < D.N; i++) { if (D.folders[D.folder[i]][0] !== 'Trades') continue; const p = String(D.line[i] || '').split(' · '), m = /^([+-])\$(\d[\d,]*(?:\.\d+)?)$/.exec(p[0]), k = p.findIndex((x) => KINDS.indexOf(x) > 0); if (!m || k < 0) continue; kind[i] = KINDS.indexOf(p[k]); cash[i] = (m[1] === '-' ? -1 : 1) * m[2].replace(/,/g, ''); bot[i] = p[k + 1] || ''; list.push(i); }
  if (!list.length) return null; const size = list.map((i) => Math.abs(cash[i])).sort((a, b) => a - b), most = size[Math.floor((size.length - 1) * .95)] || 1, big = new Float32Array(D.N); for (const i of list) big[i] = Math.sqrt(Math.min(1, Math.abs(cash[i]) / most)); return { kind, cash, bot, big, list };
}
/** what a handful of trades comes to: [{ name, kind, list, n, won, sum }], real first, then paper, then each strategy's backtest */
export function sums(M, list) {
  const at = new Map(); for (const i of list) { const k = M.kind[i], name = k === 3 ? 'Real trades' : k === 2 ? 'Paper trades' : `${M.bot[i].replace(/ \(.*/, '')} backtest`.trim(), id = `${3 - k} ${name}`; if (!at.has(id)) at.set(id, { name, kind: k, list: [], n: 0, won: 0, sum: 0 }); const o = at.get(id); o.list.push(i); o.n++; o.sum += M.cash[i]; if (M.cash[i] > 0) o.won++; }
  return [...at.keys()].sort().map((k) => at.get(k));
}
/** the spine as a calendar: `many` equal stretches of whole days, the last one (on top) ends with the newest trade. A stretch shows real money when there is any, else the backtest */
export function calendar(D, M, many) {
  const L = M.list.filter((i) => D.date[i]); if (!L.length) return null; let a = 1e9, b = 0; for (const i of L) { const d = at(D.date[i]); if (d < a) a = d; if (d > b) b = d; } const days = Math.max(1, Math.ceil((b - a + 1) / many)), out = [];
  for (let q = 0; q < many; q++) { const to = b - (many - 1 - q) * days; out.push({ from: iso(to - days + 1), to: iso(to), list: [], kind: 0, sum: 0, n: 0, won: 0, big: 0 }); } for (const i of L) out[many - 1 - Math.floor((b - at(D.date[i])) / days)].list.push(i);
  for (const s of out) { for (const i of s.list) if (M.kind[i] > s.kind) s.kind = M.kind[i]; for (const i of s.list) if (M.kind[i] === s.kind) { s.n++; s.sum += M.cash[i]; if (M.cash[i] > 0) s.won++; } }
  for (const k of [1, 2, 3]) { const S = out.filter((s) => s.kind === k), top = Math.max(1, ...S.map((s) => Math.abs(s.sum))); for (const s of S) s.big = Math.sqrt(Math.abs(s.sum) / top); } return { days, list: out };
}
export const side = (x) => (Math.round(x) < 0 ? 'down' : Math.round(x) > 0 ? 'up' : 'even');
export const dollars = (x) => (Math.round(x) < 0 ? '-' : Math.round(x) > 0 ? '+' : '') + '$' + Math.abs(Math.round(x)).toLocaleString('en-US');
