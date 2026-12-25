/* One strategy, read the same way everywhere: identity, DNA (what changed against its parent), numbers, curve, the Skeptic's words. */
import { h, arr, pick, words, human, cap, num, usd, isNum, status, line, pct, pval, tone, signed } from './_kit.js';
export function strategies(j) {
  const items = arr(j && (j.items || j.strategies || j)).filter(x => x.id != null).map(x => ({ ...x, id: String(x.id), parents: (Array.isArray(x.parents) ? x.parents : x.parent ? [x.parent] : []).map(p => String(p && p.id || p)), stats: x.stats || {} })), by = new Map(items.map(x => [x.id, x]));
  items.forEach(x => { x.kids = []; }); items.forEach(x => { x.parents = x.parents.filter(p => p !== x.id); x.up = x.parents.filter(p => by.has(p)); x.up.forEach(p => by.get(p).kids.push(x.id)); });
  return { items, by };
}
export const nm = x => words(pick(x, 'name', 'title', 'label')) || x.id;
export const dna = x => { const d = x.dna; if (!d) return []; if (Array.isArray(d)) return d.map((p, i) => typeof p === 'object' && p ? [human(pick(p, 'part', 'slot', 'kind', 'type', 'k') || 'part ' + (i + 1)), words(pick(p, 'text', 'label', 'value', 'v', 'name') ?? p)] : ['part ' + (i + 1), words(p)]); if (typeof d === 'string') return [['rule', d]]; return Object.entries(d).filter(([, v]) => v != null && words(v)).map(([k, v]) => [human(k), words(v)]); };
export function diff(a, b) { const A = new Map(dna(a)), B = new Map(b ? dna(b) : []), out = []; for (const [k, v] of A) { if (!B.has(k)) out.push([k, null, v]); else if (B.get(k) !== v) out.push([k, B.get(k), v]); } for (const [k, v] of B) if (!A.has(k)) out.push([k, v, null]); return out; }
/** the number a family is judged on: the first of these the data really holds for most strategies */
export function yard(items) { for (const [k, t, z] of [['exp_r', 'R a trade', 0], ['exp', 'a trade', 0], ['avg_r', 'R a trade', 0], ['mean_r', 'R a trade', 0], ['expectancy', 'a trade', 0], ['r', 'R', 0], ['avg', 'a trade', 0], ['pf', 'profit factor', 1], ['net', 'net $', 0], ['net_usd', 'net $', 0], ['usd', 'net $', 0], ['sharpe', 'Sharpe', 0]]) if (items.filter(x => isNum(x.stats[k])).length > items.length * .3) return { k, t, zero: z, of: x => x.stats[k] }; return null; }
export const val = (k, v) => isNum(v) ? (/(^|_)(p|pval|p_.*)$/.test(k) ? pval(v) : /usd|net|\$|money/.test(k) ? usd(v) : /^(wr|win|win_?rate|wins_pct)$/.test(k) && v <= 1 ? pct(v) : num(v)) : words(v);
const LAB = { n: 'Trades', pf: 'Profit factor', wr: 'Won', win: 'Won', dd: 'Worst drop', max_dd: 'Worst drop', maxdd: 'Worst drop', net: 'Net', exp: 'A trade', exp_r: 'R a trade', avg_r: 'R a trade', sharpe: 'Sharpe', dsr: 'Deflated Sharpe', p: 'Luck (p)', per_week: 'A week', tpw: 'Trades a week' };
export const lab = k => LAB[k] || cap(human(k));
export const table = o => h('dl.ap-dl', Object.entries(o || {}).filter(([, v]) => v != null && (typeof v !== 'object' || words(v))).map(([k, v]) => h('div', h('dt', lab(k)), h('dd', val(k, v)))));
const yr = o => Object.entries(o || {}).map(([k, v]) => [k, isNum(v) ? v : v && pick(v, 'exp_r', 'exp', 'avg_r', 'avg', 'mean', 'val', 'net', 'usd', 'pf'), v && v.n]).filter(x => isNum(x[1]));
export function bars(o, unit) { const v = yr(o); if (!v.length) return null; const m = Math.max(...v.map(x => Math.abs(x[1])), 1e-9); return h('div.st-bars', v.map(([k, x, n]) => h('div', h('span', cap(human(k)), n && h('small', ` ${num(n)}`)), h('i', { 'data-tone': x >= 0 ? 'good' : 'bad', style: { '--w': Math.abs(x) / m * 50 + '%', '--l': x >= 0 ? '50%' : 50 - Math.abs(x) / m * 50 + '%' } }), h('b', signed(x))))); }
export function sheetBody(x, T, go) {
  const P = x.up.map(p => T.by.get(p)), link = y => h('button.st-link', { type: 'button', 'data-tone': tone(y.status), onclick: () => go(y.id) }, nm(y)), D = P.length ? diff(x, P[0]) : [], sk = x.skeptic;
  const eq = x.equity || x.eq, dd = isNum(x.dd) ? x.dd : null;
  return [h('p.st-top', status(x.status), words(x.why) && h('span', words(x.why))),
    D.length ? h('section', h('h3', 'What changed from ' + nm(P[0])), h('ul.st-diff', D.map(([k, a, b]) => h('li', h('small', k), a && h('del', a), b && h('ins', b))))) : null,
    P.length > 1 ? h('p.dim', 'A cross of ', P.map((p, i) => [i ? ' and ' : '', link(p)])) : P.length ? h('p.dim', 'Comes from ', link(P[0])) : h('p.dim', x.parents.length ? 'Its parent is not in this file: ' + x.parents.join(', ') : 'A first-generation idea: no parent.'),
    h('section', h('h3', 'Numbers'), table({ ...x.stats, ...(dd != null && x.stats.dd == null ? { dd } : {}) })), eq && h('section', line(eq, { label: 'Tested result, trade by trade' })),
    x.by && x.by.year && h('section', h('h3', 'Year by year'), bars(x.by.year)), x.by && x.by.regime && h('section', h('h3', 'By environment'), bars(x.by.regime)),
    dna(x).length ? h('section', h('h3', 'Its parts'), h('dl.st-dna', dna(x).map(([k, v]) => h('div', h('dt', k), h('dd', v))))) : null,
    sk ? h('section.st-sk', h('h3', 'The Skeptic says'), typeof sk === 'string' ? h('p', sk) : Object.entries(sk).filter(([, v]) => v != null && typeof v !== 'object' || words(v)).map(([k, v]) => h('p', h('b', cap(human(k)) + ' '), val(k, v)))) : null,
    x.kids.length ? h('section', h('h3', `${x.kids.length} variation${x.kids.length > 1 ? 's' : ''} came from it`), h('div.st-links', x.kids.map(k => link(T.by.get(k))))) : null, h('p.ap-src', h('code', x.id))];
}
