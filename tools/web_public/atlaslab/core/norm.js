// ATLAS Research: one shape for an experiment, a strategy and a sentence, whatever small differences the files have. Pure (node-tested), no DOM.
//   exp(x)  -> {id, q, spec, at, res:{n, base, val, diff, ci, p, pAdj, years, verdict}, parent, by, src}      words(spec, T) -> the question in plain words
//   match(T, where) -> the rows that meet every condition      num(T, id, v) -> a value with its unit      find(T, spec) -> small honest preview numbers
const isNum = (x) => typeof x === 'number' && Number.isFinite(x);
export function exp(x) {
  if (!x || typeof x !== 'object') return null; const r = x.result || x.res || x, s = x.spec || x, base = r.base && typeof r.base === 'object' ? r.base : { n: null, val: isNum(r.base) ? r.base : null };
  return { id: String(x.id || s.id || ''), q: x.q || s.q || x.title || x.id || 'Experiment', spec: Array.isArray(s.where) && s.outcome ? s : null, at: x.at || r.at || null, src: x.src || x.by_whom || '', parents: [].concat(x.parents || x.parent || []), follow: [].concat(x.children || [], x.follow || x.followups || []), unit: x.unit || '', reason: x.reason || r.reason || '', family: x.family || '', why: x.why || '', check: x.check || null, raw: x,
    res: { n: r.n, base, val: r.val, diff: isNum(r.diff) ? r.diff : isNum(r.val) && isNum(base.val) ? r.val - base.val : null, ci: Array.isArray(r.ci) ? r.ci : null, p: r.p, pAdj: isNum(r.pAdj) ? r.pAdj : isNum(r.p_adj) ? r.p_adj : isNum(x.falseAlarm) ? x.falseAlarm : null, years: Array.isArray(r.years) ? r.years : [], verdict: x.verdict || r.verdict || '' } };
}
const OPS = { '>': 'above', '<': 'below', '>=': 'at least', '<=': 'at most', '==': 'is', in: 'is one of' };
export function num(T, id, v, d) {
  const f = T && T.feature(id), u = f ? f.unit : ''; if (v == null || !isNum(v)) return v == null ? '\u2013' : String(v);
  if (u === '0/1') return v ? 'yes' : 'no'; const a = Math.abs(v), k = d != null ? d : u === 'points' && a >= 100 ? 0 : a >= 100 ? 0 : a >= 10 ? 1 : 2, t = v.toLocaleString('en-US', { minimumFractionDigits: Number.isInteger(v) && d == null ? 0 : k, maximumFractionDigits: k }).replace('-', '\u2212');
  return u === '%' ? t + '%' : u === 'ATR' ? t + ' ATR' : u === 'points' ? t + ' pts' : u === '$ billion' ? '$' + t + 'B' : t;
}
export function cond(c, T) {
  const f = T && T.feature(c.f), n = f ? f.label : c.f; if (f && f.unit === '0/1' && c.op === '==') return (c.v ? '' : 'not ') + n; if (c.op === 'in') return n + ' is one of ' + [].concat(c.v).join(', ');
  return `${n} ${OPS[c.op] || c.op} ${num(T, c.f, c.v)}`;
}
const low = (t) => (/^[A-Z][a-z]/.test(t) && !/^(Asia|London|Fed|January|Monday)/.test(t) ? t[0].toLowerCase() + t.slice(1) : t);
export function target(o, T) { const f = T && T.feature(o.f), n = low(f ? f.label : o.f); return o.stat === 'prob' ? 'how often ' + (o.op && !(f && f.unit === '0/1') ? `is the ${low(cond({ f: o.f, op: o.op, v: o.v }, T))}` : `does this happen: ${n}`) : `what is the ${o.stat === 'median' ? 'median' : 'average'} ${n}`; }
const says = (c, T) => { const f = T && T.feature(c.f); if (f && f.unit === '0/1') return (c.v ? 'it is: ' : 'it is not: ') + low(f.label); return low(cond(c, T)).replace(/ (above|below|at least|at most) /, ' is $1 '); };
/** the question in plain words */
export const words = (s, T) => (s ? `${s.where.length ? 'When ' + s.where.map((c) => says(c, T)).join(' and ') : 'On any day'}, ${target(s.outcome, T)}?` : '');
// the time an outcome starts to be measured (all others: the 09:30 open). A condition known later than that already holds part of the answer.
const START = { rest1000_atr: '10:00', brk_dir: '10:00', brk_min: '10:00', brk_ok: '10:00', rest1030_atr: '10:30', pm_ret_atr: '12:00', last_hr_atr: '15:00' };
export function overlap(T, s) { const t0 = START[s.outcome.f] || '09:30', f = s.where.map((c) => T.feature(c.f)).find((x) => x && x.knownAt > t0); return f ? `${f.label} is only known at ${f.knownAt}, but this outcome starts at ${t0}. Part of the answer has already happened, so it is not something you could trade.` : ''; }
const TEST = { '>': (a, b) => a > b, '<': (a, b) => a < b, '>=': (a, b) => a >= b, '<=': (a, b) => a <= b, '==': (a, b) => a === b, in: (a, b) => [].concat(b).includes(a) };
export const match = (T, where, rows) => (rows || T.rows).filter((r) => (where || []).every((c) => { const v = T.get(r, c.f); return v != null && TEST[c.op] && TEST[c.op](v, c.v); }));
/** the value of an outcome (or a chance) over rows: what an experiment measures, without the error bars */
export function measure(T, o, rows) {
  const v = rows.map((r) => T.get(r, o.f)).filter((x) => x != null); if (!v.length) return { n: 0, val: null };
  if (o.stat === 'prob') { const t = TEST[o.op || '=='], w = o.op ? o.v : 1; return { n: v.length, val: v.filter((x) => t(x, w)).length / v.length }; }
  if (o.stat === 'median') { const s = v.slice().sort((a, b) => a - b), m = s.length >> 1; return { n: v.length, val: s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2 }; }
  return { n: v.length, val: v.reduce((a, b) => a + b, 0) / v.length };
}
export function show(T, o, v, signed) { if (!isNum(v)) return '\u2013'; const t = o && o.stat === 'prob' ? (v * 100).toFixed(0).replace('-', '\u2212') + '%' : o ? num(T, o.f, v, undefined) : v.toFixed(3).replace('-', '\u2212'); return (signed && v > 0 ? '+' : '') + t; }
/** a value of experiment x in its own unit: the engine's facts are not all in the session table, then the unit written in the record is used */
export function val(x, T, v, signed) {
  const o = x.spec && x.spec.outcome; if (!isNum(v)) return '\u2013'; if (o && (o.stat === 'prob' || (T && T.feature(o.f)))) return show(T, o, v, signed);
  if (/yes/.test(x.unit)) return show(null, { stat: 'prob' }, v, signed); return (signed && v > 0 ? '+' : '') + v.toFixed(2).replace('-', '\u2212') + (/normal day|ATR/i.test(x.unit) ? ' ATR' : '');
}
/** the finding as a headline (what happened, against any day) and the condition under it; the plain question when the record is not worded that way */
export function finding(x, T) {
  const m = /^When (.+), is this (?:different from other days|more or less likely|different|likely): (.+)\?$/.exec(x.q), r = x.res; if (!isNum(r.val) || !isNum(r.base.val)) return { t: x.q, s: '', key: x.q };
  if (!m) { const o = x.spec && x.spec.outcome, f = o && T && T.feature(o.f); if (!f || !x.spec.where.length || !known(x, T)) return { t: x.q, s: '', key: x.q }; const n = o.op && o.stat === 'prob' && f.unit !== '0/1' ? cond({ f: o.f, op: o.op, v: o.v }, T) : f.label; return { t: `${n}: ${val(x, T, r.val)} instead of ${val(x, T, r.base.val)}`, s: 'On days when ' + x.spec.where.map((c) => says(c, T)).join(' and ') + '.', key: f.id + '|' + x.spec.where[0].f }; }
  const o = m[2][0].toUpperCase() + m[2].slice(1); return { t: `${o}: ${val(x, T, r.val)} instead of ${val(x, T, r.base.val)}`, s: 'On days with ' + m[1] + '.', key: o + '|' + m[1].split(' and ')[0].replace(/[\d.\u2212-]+/g, '') };
}
export const isStrat = (x) => x.raw.kind === 'strategy';
export const known = (x, T) => !!(T && x.spec && T.feature(x.spec.outcome.f) && x.spec.where.every((c) => T.feature(c.f)));
export function pctRank(list, v) { const a = list.filter(isNum); return a.length && isNum(v) ? a.filter((x) => x < v).length / a.length : null; }

/** the sessions most like one session, by what was known at 09:30 only, taken from sessions BEFORE it (no look-ahead) */
const NEAR = ['vxn_prev', 'atr14_pct', 'vix_chg', 'prev_ret_pct', 'prev_rng_atr', 'prev_close_loc', 'ret5', 'ret20', 'dd20_atr', 'on_rng_atr', 'on_ret_atr', 'on_eff', 'gap_atr', 'open_loc', 'nq_es_on', 'ev_any'];
export function near(T, day, k = 8) {
  const at = T.rows.findIndex((r) => r[0] === day), me = T.rows[at], past = T.rows.slice(0, at), f = NEAR.filter((x) => T.has(x) && T.get(me, x) != null); if (at < 100 || f.length < 6) return [];
  const st = f.map((x) => { const v = past.map((r) => T.get(r, x)).filter(isNum), m = v.reduce((a, b) => a + b, 0) / v.length; return [m, Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / v.length) || 1]; });
  return past.map((r) => { let d = 0, n = 0; f.forEach((x, i) => { const v = T.get(r, x); if (v != null) { const z = Math.max(-3, Math.min(3, (v - st[i][0]) / st[i][1])) - Math.max(-3, Math.min(3, (T.get(me, x) - st[i][0]) / st[i][1])); d += z * z; n++; } }); return { day: r[0], row: r, d: n >= f.length * 0.8 ? Math.sqrt(d / n) : Infinity }; }).filter((x) => Number.isFinite(x.d) && T.get(x.row, 'ret_atr') != null).sort((a, b) => a.d - b.d).slice(0, k);
}
export function strat(x) {
  const all = x.stats || {}, s = all.search && typeof all.search === 'object' ? all.search : all, pick = (...k) => { for (const n of k) if (isNum(s[n])) return s[n]; return null; };
  return { id: String(x.id), name: x.name || x.id, status: x.status || 'Unexplored', why: x.why || '', at: x.at || x.updated || null, dna: x.dna || null, parents: x.parents || [], children: x.children || [], equity: Array.isArray(x.equity) ? x.equity : [], by: x.by || {}, skeptic: x.skeptic || null, raw: x, search: s, confirm: all.confirm || null, sealed: all.sealed || all.holdout || x.sealed || null, family: x.family || '', change: x.change || '', origin: x.origin || '', holm: x.holmP, luck: x.luck, spread: x.spread || null, examples: x.examples || [], known: x.known || null, dds: Array.isArray(x.dd) ? x.dd : null,
    n: pick('n', 'trades'), pf: pick('pf', 'profitFactor', 'profit_factor'), win: pick('win', 'wr', 'winRate', 'win_rate'), net: pick('net', 'net_usd', 'netUsd', 'usd'), exp: pick('exp', 'expectancy', 'avg', 'mean', 'avg_usd'), dd: isNum(x.dd) ? x.dd : pick('dd', 'maxDd', 'max_dd'), sharpe: pick('sharpe', 'sr') };
}
