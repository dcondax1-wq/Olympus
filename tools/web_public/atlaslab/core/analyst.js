// ATLAS Research: the analyst. A plain question -> a structured experiment -> run -> an answer in plain words, facts / estimates /
// hypotheses / unknowns kept apart. No AI key needed, no network of its own, no page: pages/analyst.js draws it, node tests it.
//   prepare(sessions, features) -> table   the session table plus a few columns made from it
//   parse(text, T) -> { kind, spec?, ... }  what the question asks for
//   answer(text, ctx) -> reply              ctx = { T, data: { experiments, strategies, ... }, mem: [experiments kept on this phone], hashes: Set, last }
//   reply = { kind, title, lines: [{ k: 'fact'|'estimate'|'idea'|'unknown', t }], spec?, result?, chart?, table?, dates?, follow: [{ q, spec?, needs? }], needs?, source }
// Look-ahead: a condition may only use what was known before the outcome begins (START below). When a question breaks that, the outcome
// is moved to the part of the day still ahead, or the answer says "this describes the same day, it is not a signal".
import { run, hash, pick, holds, getter } from './exp.js?v=1';

export const HOLD_FROM = '2026-07-01', TEST_TO = '2026-06-30', COST_MNQ = 2.4;

/* ---------- the table ---------- */
const sgn = (x) => (x > 0 ? 1 : x < 0 ? -1 : 0);
const EXTRA = [
  { id: 'abs_ret_pts', label: 'Size of the cash session move', unit: 'points', knownAt: '16:00', from: ['ret_pts'], fn: (a) => Math.abs(a), role: 'outcome', how: 'absolute 09:30 to 16:00 move' },
  { id: 'gap_abs', label: 'Size of the opening gap', unit: 'ATR', knownAt: '09:30', from: ['gap_atr'], fn: (a) => Math.abs(a), role: 'context', how: 'absolute opening gap' },
  { id: 'gapgo_atr', label: 'Open to close, in the gap\'s direction', unit: 'ATR', knownAt: '16:00', from: ['gap_atr', 'ret_atr'], fn: (a, b) => sgn(a) * b, role: 'outcome', how: 'cash move, sign flipped on gap-down days' },
  { id: 'mom30_atr', label: '10:00 to the close, in the first 30 minutes\' direction', unit: 'ATR', knownAt: '16:00', from: ['or30_ret_atr', 'rest1000_atr'], fn: (a, b) => sgn(a) * b, role: 'outcome', how: 'plus = the first half hour carried on, minus = it turned' },
  { id: 'mom60_atr', label: '10:30 to the close, in the first hour\'s direction', unit: 'ATR', knownAt: '16:00', from: ['ib_ret_atr', 'rest1030_atr'], fn: (a, b) => sgn(a) * b, role: 'outcome', how: 'plus = the first hour carried on, minus = it turned' },
  { id: 'follow_atr', label: 'Open to close, in the last session\'s direction', unit: 'ATR', knownAt: '16:00', from: ['prev_rth_ret_atr', 'ret_atr'], fn: (a, b) => sgn(a) * b, role: 'outcome', how: 'plus = the last session carried on, minus = it turned' },
];
export function prepare(s, f) {
  const cols = s.cols.slice(), feats = {};
  for (const x of (f && f.features) || []) feats[x.id] = x;
  const add = EXTRA.filter((e) => cols.indexOf(e.id) < 0 && e.from.every((c) => cols.indexOf(c) >= 0)), at = add.map((e) => e.from.map((c) => cols.indexOf(c)));
  const rows = s.rows.map((r) => r.concat(add.map((e, i) => { const a = at[i].map((k) => r[k]); return a.some((v) => v == null) ? null : e.fn(...a); })));
  for (const e of add) { cols.push(e.id); feats[e.id] = { id: e.id, label: e.label, unit: e.unit, knownAt: e.knownAt, role: e.role, how: e.how }; }
  for (const c of cols) if (c !== 'date' && !feats[c]) feats[c] = { id: c, label: c, unit: '', knownAt: '16:00', role: 'outcome', how: '' };
  return { cols, rows, feats, at: s.at || '', source: s.source || 'the session table', last: rows.length ? rows[rows.length - 1][0] : '' };
}

/* when the thing measured begins (ET). A condition known later than this overlaps the answer. */
const START = { rest1000_atr: '10:00', mom30_atr: '10:00', brk_dir: '10:00', brk_min: '10:00', brk_ok: '10:00', rest1030_atr: '10:30', mom60_atr: '10:30', pm_ret_atr: '12:00', last_hr_atr: '15:00', cc_ret_pct: '00:00',
  or5_ret_atr: '09:30', or15_rng_atr: '09:30', or15_ret_atr: '09:30', or30_rng_atr: '09:30', or30_ret_atr: '09:30', or30_eff: '09:30', or30_vol_rel: '09:30', or30_took_onh: '09:30', or30_took_onl: '09:30', ib_rng_atr: '09:30', ib_ret_atr: '09:30', ib_close_loc: '09:30', am_ret_atr: '09:30', am_rng_atr: '09:30', am_eff: '09:30',
  on_rng_atr: '00:00', on_ret_atr: '00:00', on_eff: '00:00', on_vol_rel: '00:00', gap_atr: '00:00', gap_abs: '00:00', gap_pct: '00:00', asia_rng_atr: '00:00', asia_ret_atr: '00:00', ldn_rng_atr: '02:00', ldn_ret_atr: '02:00', ldn_sweep: '02:00', news_ret_atr: '08:30' };
export const knownAt = (T, f) => (f[0] === '_' ? '00:00' : (T.feats[f] || {}).knownAt || '16:00');
export const startOf = (f) => START[f] || '09:30';
/** conditions that were not known yet when the outcome began */
export const leaks = (T, spec) => (spec.where || []).map((w) => w.f).concat(spec.by ? [spec.by] : []).filter((f) => knownAt(T, f) > startOf(spec.outcome.f));

/* ---------- words -> outcomes ---------- */
const O = (f, stat, op, v) => (op ? { f, stat, op, v } : { f, stat });
const DIR = { '00:00': O('ret_atr', 'mean'), '09:30': O('ret_atr', 'mean'), '10:00': O('rest1000_atr', 'mean'), '10:30': O('rest1030_atr', 'mean'), '12:00': O('pm_ret_atr', 'mean') };
const DIRS = ['ret_atr', 'ret_pts', 'ret_pct', 'up', 'rest1000_atr', 'rest1030_atr', 'pm_ret_atr', 'close_loc'];
const OUT = [
  [/\b(how often|chance|odds|probability|likely)\b(?:(?!\b(?:after|when|if|once)\b)[^?.]){0,40}\b(overnight|globex) (high|low)\b[^?.]{0,14}\b(swept|taken|broken|hit|raided|sweep\w*)?/, (m) => O(m[3] === 'high' ? 'or30_took_onh' : 'or30_took_onl', 'prob', '==', 1), 1],
  [/\b(gap)s?\b[^?.]{0,24}\b(fill|filled|fills|filling|close[sd]?)\b|\bgap[- ]fills?\b|\bfill(s|ed)?\b[^?.]{0,14}\bgaps?\b/, () => O('gap_filled', 'prob', '==', 1), 1],
  [/\b(first|initial) (30|thirty)[- ]?min\w*( range| candle)?\b[^?.]{0,20}\b(carry|carries|continu\w*|hold|follow)\b|\bopening (drive|move)\b[^?.]{0,20}\b(continu\w*|carr\w*|follow\w*|hold\w*)\b|\bmomentum\b/, () => O('mom30_atr', 'mean')],
  [/\bfirst hour\b[^?.]{0,20}\b(carry|carries|continu\w*|hold|follow\w*|predict\w*|direction)\b/, () => O('mom60_atr', 'mean')],
  [/\bgap[- ]and[- ]go\b|\bgap\b[^?.]{0,20}\b(continu\w*|carr\w*|go)\b/, () => O('gapgo_atr', 'mean')],
  [/\b(breakouts?|breaks?|range break)\b[^?.]{0,28}\b(hold|holds|held|work|works|succeed|genuine|real|stick)\b|\b(genuine|real|failed|false|fake) (breakouts?|breaks?)\b|\bopening range breakouts?\b|\borb\b|\bfakeouts?\b/, () => O('brk_ok', 'prob', '==', 1)],
  [/\b(reversal|reverse|reverses|turnaround) days?\b|\bdays? (that )?reverses?\b/, () => O('reversal_day', 'prob', '==', 1)],
  [/\btrend(ing)? days?\b/, () => O('trend_day', 'prob', '==', 1)],
  [/\b(\d{2,4})[- ]?(points?|pts?)\b/, (m) => O('abs_ret_pts', 'prob', '>=', +m[1])],
  [/\b(big|bigger|large|larger|huge|unusually large|explosive|wild) (directional )?(moves?|movements?|days?)\b/, () => O('big_day', 'prob', '==', 1)],
  [/\b(when|what time|how early|how late)\b[^?.]{0,30}\bhigh (of (the )?day )?(form|made|set|print|come|happen|in)\w*|\btime of (the )?(day'?s )?high\b|\bhigh of (the )?day\b/, () => O('hi_min', 'median')],
  [/\b(when|what time|how early|how late)\b[^?.]{0,30}\blow (of (the )?day )?(form|made|set|print|come|happen|in)\w*|\btime of (the )?(day'?s )?low\b|\blow of (the )?day\b/, () => O('lo_min', 'median')],
  [/\b(take|takes|took|taken|break|breaks|reach|reaches|trade[sd]? (through|above)|hit|hits|touch\w*)\b[^?.]{0,14}\b(yesterday'?s|the previous day'?s|previous day|prior day'?s?|pdh)\b ?(high)?(?! ?low)/, (m) => (/low|pdl/.test(m[0]) ? O('took_pdl', 'prob', '==', 1) : O('took_pdh', 'prob', '==', 1))],
  [/\b(take|takes|took|taken|break|breaks|reach|reaches|trade[sd]? (through|below)|hit|hits|touch\w*)\b[^?.]{0,14}\b(yesterday'?s|the previous day'?s|previous day|prior day'?s?|pdl)\b ?low/, () => O('took_pdl', 'prob', '==', 1)],
  [/\b(last|final) hour\b|\bpower hour\b|\binto the close\b|\bclosing auction\b/, () => O('last_hr_atr', 'mean')],
  [/\bafternoons?\b|\bafter (lunch|noon)\b|\bnoon to (the )?close\b/, () => O('pm_ret_atr', 'mean')],
  [/\b(rest of the day|10(:00)?( am)? to (the )?close|after 10(:00)?( am)?)\b/, () => O('rest1000_atr', 'mean')],
  [/\bfirst (30|thirty)[- ]?min\w*\b[^?.]{0,12}\b(range|volatil\w*|size)\b|\b(range|volatility) of the first (30|thirty)\b/, () => O('or30_rng_atr', 'mean')],
  [/\bfirst (30|thirty)[- ]?min\w*\b/, () => O('or30_ret_atr', 'mean')],
  [/\bfirst (15|fifteen)[- ]?min\w*\b/, () => O('or15_ret_atr', 'mean')],
  [/\bfirst hour\b[^?.]{0,12}\b(range|volatil\w*|size)\b/, () => O('ib_rng_atr', 'mean')],
  [/\bfirst hour\b/, () => O('ib_ret_atr', 'mean')],
  [/\bmornings?\b/, () => O('am_ret_atr', 'mean')],
  [/\bovernight range\b/, () => O('on_rng_atr', 'mean')],
  [/\bovernight\b[^?.]{0,14}\b(returns?|moves?|drift)\b/, () => O('on_ret_atr', 'mean')],
  [/\b(close to close|hold(ing)? overnight)\b/, () => O('cc_ret_pct', 'mean')],
  [/\b(range|volatil\w*|how (big|far|much does|wide)|ranges|expansion|expected range|quiet\w*|calm\w*|busy|choppy|moves? (the )?most|biggest|wild\w*)\b/, (m, t) => (/\bin points|points|pts\b/.test(t) ? O('rth_rng_pts', 'mean') : O('rth_rng_atr', 'mean'))],
  [/\b(efficien\w*|directional|trendy|trend(s|ing)?( more)?|rotat\w*)\b/, () => O('rth_eff', 'mean')],
  [/\b(how often|chance|probability|percent|odds|likely|likelihood|win rate)\b/, () => O('up', 'prob', '==', 1)],
  [/\b(higher|up|green|bullish|rall(y|ies)|rise|rises|positive|down|lower|red|bearish|fall|falls|sell ?off|negative|direction|returns?|perform\w*|happens?|move|moves|best|worst|average|close|edge|make money|profit\w*|dollars?)\b/, () => O('ret_atr', 'mean')],
];

/* ---------- words -> conditions ---------- */
const q = (T, f, k) => { const g = getter(T, f), a = T.rows.filter((r) => r[0] <= TEST_TO).map(g).filter((v) => typeof v === 'number').sort((x, y) => x - y); return a.length ? +a[Math.floor(a.length * k)].toFixed(2) : 0; };
const w = (f, op, v) => ({ f, op, v }), flag = (f) => () => [w(f, '==', 1)];
const cmp = (s) => (/\b(under|below|less|lower|smaller|<|beneath)\b|</.test(s) ? '<' : '>');
const BIG = '(?:big|large|huge|wide|strong|high|heavy|elevated|unusually high|expanded|loud|above[- ]average)', SMALL = '(?:small|tiny|narrow|tight|weak|low|light|quiet|calm|compressed|below[- ]average)';
const sized = (noun, f) => [
  [new RegExp(`\\b${BIG} (?:the )?${noun}\\b|\\b${noun}\\b (?:is|was|are|were|gets?)? ?(?:unusually |very |really )?(?:big|large|huge|wide|strong|high|heavy|elevated|expanded|expands?)\\b`), (m, T) => [w(f, '>=', q(T, f, 0.8))]],
  [new RegExp(`\\b${SMALL} (?:the )?${noun}\\b|\\b${noun}\\b (?:is|was|are|were|gets?)? ?(?:unusually |very |really )?(?:small|tiny|narrow|tight|weak|low|light|quiet|calm|compressed|contracts?)\\b`), (m, T) => [w(f, '<=', q(T, f, 0.2))]],
  [new RegExp(`\\b${noun}\\b (?:is |was )?(over|above|under|below|more than|less than|greater than|at least) (\\d+(?:\\.\\d+)?) ?(?:x )?atr`), (m) => [w(f, cmp(m[1]), +m[2])]],
];
const DOW = { monday: 1, tuesday: 2, wednesday: 3, thursday: 4, friday: 5 }, MON = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'];
const COND = [
  // NQ against ES first: they hold words the others would eat
  [/\b(sweep|sweeps|swept|take|takes|took|break|breaks|raid\w*)\b[^?.]{0,24}\b(overnight|globex) high\b[^?.]{0,30}\bes\b[^?.]{0,24}\b(fail\w*|not|doesn'?t|diverg\w*|disagree\w*)\b[^?.]{0,18}/, () => [w('smt_on', '==', 1), w('on_took_pdh', '==', 1)], 'smt'],
  [/\b(sweep|sweeps|swept|take|takes|took|break|breaks|raid\w*)\b[^?.]{0,24}\b(overnight|globex) low\b[^?.]{0,30}\bes\b[^?.]{0,24}\b(fail\w*|not|doesn'?t|diverg\w*|disagree\w*)\b[^?.]{0,18}/, () => [w('smt_on', '==', -1), w('on_took_pdl', '==', 1)], 'smt'],
  [/\b(nq and es|es and nq|es|correlated markets|the markets)\b[^?.]{0,24}\b(disagree\w*|diverge\w*|fails? to confirm|does not confirm|doesn'?t confirm)\b|\bsmt( divergence)?\b/, () => [w('smt_on', 'in', [-1, 1])], 'smt2'],
  [/\bnq (is |was )?(stronger|outperform\w*|leading|leads)( than| over)?( es)?( overnight)?\b/, (m, T) => [w('nq_es_on', '>=', q(T, 'nq_es_on', 0.8))]],
  [/\bnq (is |was )?(weaker|underperform\w*|lagging|lags)( than)?( es)?( overnight)?\b/, (m, T) => [w('nq_es_on', '<=', q(T, 'nq_es_on', 0.2))]],
  [/\b(sweep|sweeps|swept|take|takes|took|taken|break|breaks|raid\w*)\b[^?.]{0,18}\b(overnight|globex) high\b|\b(overnight|globex) high\b[^?.]{0,12}\b(sweep\w*|swept|taken|break\w*|broken|raid\w*)\b/, flag('or30_took_onh')],
  [/\b(sweep|sweeps|swept|take|takes|took|taken|break|breaks|raid\w*)\b[^?.]{0,18}\b(overnight|globex) low\b|\b(overnight|globex) low\b[^?.]{0,12}\b(sweep\w*|swept|taken|break\w*|broken|raid\w*)\b/, flag('or30_took_onl')],
  [/\blondon\b[^?.]{0,20}\b(sweep\w*|swept|take|takes|took|raid\w*|break\w*)\b[^?.]{0,16}\b(asian?)( session)?( range)?( high)?\b(?! low)/, (m) => (/high/.test(m[0]) ? [w('ldn_sweep', '==', 1)] : [w('ldn_sweep', 'in', [-1, 1, 2])])],
  [/\blondon\b[^?.]{0,20}\b(sweep\w*|swept|take|takes|took|raid\w*|break\w*)\b[^?.]{0,16}\basian? (session )?low\b/, () => [w('ldn_sweep', '==', -1)]],
  [/\b(opens?|opening|opened)\b[^?.]{0,16}\babove\b[^?.]{0,20}\b(yesterday'?s?|prior day'?s?|previous day'?s?|pdh)\b( high| range)?/, () => [w('open_vs_prev', '==', 1)]],
  [/\b(opens?|opening|opened)\b[^?.]{0,16}\bbelow\b[^?.]{0,20}\b(yesterday'?s?|prior day'?s?|previous day'?s?|pdl)\b( low| range)?/, () => [w('open_vs_prev', '==', -1)]],
  [/\b(opens?|opening|opened)\b[^?.]{0,16}\binside\b[^?.]{0,20}\b(yesterday'?s?|prior day'?s?|previous day'?s?)\b( range)?/, () => [w('open_vs_prev', '==', 0)]],
  [/\bgaps? (up|higher)\b(?: (?:by |of )?(?:more than|over|above|at least) (\d+(?:\.\d+)?) ?(%|percent|atr)?)?|\b(?:up|bullish|positive)[- ]gaps?\b|\bopens? higher\b/, (m) => (m[2] ? [w(/%|percent/.test(m[3] || '') ? 'gap_pct' : 'gap_atr', '>=', +m[2])] : [w('gap_atr', '>=', /big|large/.test(m.input) ? 0.5 : 0.1)])],
  [/\bgaps? (down|lower)\b(?: (?:by |of )?(?:more than|over|above|at least) (\d+(?:\.\d+)?) ?(%|percent|atr)?)?|\b(?:down|bearish|negative)[- ]gaps?\b|\bopens? lower\b/, (m) => (m[2] ? [w(/%|percent/.test(m[3] || '') ? 'gap_pct' : 'gap_atr', '<=', -m[2])] : [w('gap_atr', '<=', /big|large/.test(m.input) ? -0.5 : -0.1)])],
  [/\b(big|large|huge) (opening )?gaps?\b/, () => [w('gap_abs', '>=', 0.5)]],
  [/\b(small|tiny) (opening )?gaps?\b/, () => [w('gap_abs', '<=', 0.15)]],
  [/\bcpi\b/, flag('ev_cpi')], [/\bppi\b/, flag('ev_ppi')], [/\b(nfp|non-?farm\w*|jobs? (report|day)s?|employment reports?|payrolls?)\b/, flag('ev_nfp')], [/\b(fomc|fed (day|decision|meeting)s?|federal reserve|rate decisions?)\b/, flag('ev_fomc')],
  [/\b(no news|without news|news[- ]free|non[- ]news)( days?)?\b/, () => [w('ev_any', '==', 0)]],
  [/\b(news|economic release|release|event) days?\b|\beconomic (releases?|news|events?)\b/, flag('ev_any')],
  [/\b(quad(ruple)? witching|quarterly expir\w*)( week)?\b/, flag('quad_week')], [/\b(op-?ex|options? expir\w*|expiration)( week| periods?)?\b/, flag('opex_week')], [/\broll(over)?( week| periods?)?\b/, flag('roll_week')],
  [/\b(after|following) (a |the )?holidays?\b/, flag('after_holiday')], [/\b(half|early[- ]close|shortened)[- ](days?|sessions?)\b|\bearly close\b/, flag('half_day')],
  [/\b(last|final) (\w+ )?(trading )?days? of (the |a )?month\b|\bmonth[- ]end\b|\bend of (the )?month\b/, () => [w('tdm_left', '<=', 1)]], [/\b(first|start|beginning) (\w+ )?(trading )?(days? )?of (the |a )?month\b|\bturn of (the )?month\b/, () => [w('tdm', '<=', 3)]],
  [/\bvix\b[^?.]{0,12}\b(over|above|under|below|more than|less than|greater than|at least|>|<)\s?(\d+(?:\.\d+)?)/, (m) => [w('vix_prev', cmp(m[1]), +m[2])]],
  [/\bvix\b[^?.]{0,16}\b(spik\w*|jump\w*|rises?|rising|rose|up)\b/, (m, T) => [w('vix_chg', '>=', q(T, 'vix_chg', 0.9))]], [/\bvix\b[^?.]{0,16}\b(drop\w*|falls?|falling|fell|down|crush\w*)\b/, (m, T) => [w('vix_chg', '<=', q(T, 'vix_chg', 0.1))]],
  [/\b(vix term structure|term structure|backwardation)\b/, () => [w('vix_term', '>', 1)]],
  [/\b(negative|short|low) (dealer )?(gamma|gex)\b/, (m, T) => [w('gex_prev', '<=', q(T, 'gex_prev', 0.2))]], [/\b(positive|high|long) (dealer )?(gamma|gex)\b/, (m, T) => [w('gex_prev', '>=', q(T, 'gex_prev', 0.8))]],
  ...sized('(?:dix|dark[- ]?pool(?: buying)?)', 'dix_prev'), ...sized('vix', 'vix_prev'), ...sized('vxn', 'vxn_prev'),
  ...sized('overnight range', 'on_rng_atr'), ...sized('overnight volume', 'on_vol_rel'), ...sized('asian? (?:session )?range', 'asia_rng_atr'), ...sized('london (?:session )?range', 'ldn_rng_atr'),
  ...sized('(?:first hour|initial balance)(?: range)?', 'ib_rng_atr'), ...sized('(?:first (?:30|thirty)[- ]?min\\w*|opening)(?: range)?', 'or30_rng_atr'),
  [/\bfirst (?:30|thirty)[- ]?min\w* (?:is |are |goes? |closes? )?(?:up|green|bullish|positive)\b|\bup in the first (?:30|thirty)[- ]?min\w*/, () => [w('or30_ret_atr', '>', 0)]], [/\bfirst (?:30|thirty)[- ]?min\w* (?:is |are |goes? |closes? )?(?:down|red|bearish|negative)\b/, () => [w('or30_ret_atr', '<', 0)]],
  [/\bfirst hour (?:is |goes? |closes? )?(?:up|green|bullish|positive)\b/, () => [w('ib_ret_atr', '>', 0)]], [/\bfirst hour (?:is |goes? |closes? )?(?:down|red|bearish|negative)\b/, () => [w('ib_ret_atr', '<', 0)]],
  [/\bmorning (?:is |was |goes? )?(?:up|green|bullish|positive)\b/, () => [w('am_ret_atr', '>', 0)]], [/\bmorning (?:is |was |goes? )?(?:down|red|bearish|negative)\b/, () => [w('am_ret_atr', '<', 0)]],
  [/\b(?:strong|bullish|up|positive|rallies|green) overnight(?: session| move)?\b|\bovernight (?:session |move )?(?:is |was |rallies )?(?:up|higher|green|strong|bullish|positive|rall\w*)\b/, () => [w('on_ret_atr', '>=', 0.2)]], [/\b(?:weak|bearish|down|negative|red) overnight(?: session| move)?\b|\bovernight (?:session |move )?(?:is |was )?(?:down|lower|red|weak|bearish|negative|sell\w*)\b/, () => [w('on_ret_atr', '<=', -0.2)]],
  [/\b(quiet|calm|narrow|dull|tight) overnight\b|\bovernight (?:is |was )?(quiet|calm|narrow|dull|tight)\b/, (m, T) => [w('on_rng_atr', '<=', q(T, 'on_rng_atr', 0.2))]], [/\b(wild|busy|wide|volatile) overnight\b|\bovernight (?:is |was )?(wild|busy|wide|volatile)\b/, (m, T) => [w('on_rng_atr', '>=', q(T, 'on_rng_atr', 0.8))]],
  [/\b(inside day)s?\b/, flag('prev_inside')], [/\bnr7\b|\bnarrowest (range )?(of|in) (7|seven)\b/, flag('nr7')],
  [/\b(compress\w*|consolidat\w*|squeeze|contraction|quiet stretch|low volatility( periods?)?|volatility (is )?low|declining volatility)\b/, (m, T) => [w('rng5_20', '<=', q(T, 'rng5_20', 0.2))]], [/\bhigh volatility( periods?| days?)?\b|\bvolatility (is )?high\b|\bvolatile (periods?|markets?|times)\b/, (m, T) => [w('atr14_pct', '>=', q(T, 'atr14_pct', 0.8))]],
  [/\b(two|three|four|five|[2-6]) (?:straight |consecutive |\w+ )?(up|green|higher|winning|positive|down|red|lower|losing|negative) (?:days?|closes?|sessions?)(?: in a row)?\b/, (m) => { const n = { two: 2, three: 3, four: 4, five: 5 }[m[1]] || +m[1]; return [/up|green|higher|winning|positive/.test(m[2]) ? w('streak', '>=', n) : w('streak', '<=', -n)]; }],
  [/\b(?:after|following|yesterday was|previous day was|prior day was|last session was)\b (?:a |an |the )?(?:big|large|strong|huge)? ?(?:up|green|bullish|winning) (?:day|session|close)\b/, (m) => [w('prev_ret_pct', '>=', /big|large|strong|huge/.test(m[0]) ? 1.5 : 0)]],
  [/\b(?:after|following|yesterday was|previous day was|prior day was|last session was)\b (?:a |an |the )?(?:big|large|strong|huge|hard)? ?(?:down|red|bearish|losing|selloff) ?(?:day|session|close)?\b/, (m) => [w('prev_ret_pct', '<=', /big|large|strong|huge|hard/.test(m[0]) ? -1.5 : 0)]],
  [/\b(?:after|following)\b (?:a |an |the )?trend(?:ing)? days?\b/, () => [w('prev_eff', '>=', 0.6), w('prev_rng_atr', '>=', 0.8)]], [/\b(?:after|following)\b (?:a |an |the )?(?:big|wide|large)[- ](?:range )?days?\b/, (m, T) => [w('prev_rng_atr', '>=', q(T, 'prev_rng_atr', 0.8))]], [/\b(?:after|following)\b (?:a |an |the )?(?:quiet|narrow|small|calm)[- ](?:range )?days?\b/, (m, T) => [w('prev_rng_atr', '<=', q(T, 'prev_rng_atr', 0.2))]],
  [/\b(oversold|sharp (drop|decline)|pullback)\b/, (m, T) => [w('ret5', '<=', q(T, 'ret5', 0.1))]], [/\b(overbought|extended)\b/, (m, T) => [w('sma20_atr', '>=', q(T, 'sma20_atr', 0.9))]],
  [/\b(uptrend|above (the |its )?(20|twenty)[- ]day( average)?)\b/, () => [w('sma20_atr', '>', 0)]], [/\b(downtrend|below (the |its )?(20|twenty)[- ]day( average)?)\b/, () => [w('sma20_atr', '<', 0)]],
];

/* things "by", and nouns for "does A affect B" */
const NOUN = [[/overnight range/, 'on_rng_atr'], [/overnight volume/, 'on_vol_rel'], [/overnight (move|direction|return)|overnight/, 'on_ret_atr'], [/opening location|where (it|nq|price) opens?/, 'open_loc'], [/gaps?( size)?/, 'gap_atr'], [/previous day'?s? direction|yesterday'?s direction|prior day'?s? direction/, 'prev_ret_pct'], [/yesterday'?s range|previous day'?s range|prior day'?s range/, 'prev_rng_atr'], [/yesterday'?s close|where yesterday closed/, 'prev_close_loc'],
  [/asia\w*( session)?/, 'asia_rng_atr'], [/london( session)?/, 'ldn_rng_atr'], [/vxn/, 'vxn_prev'], [/vix|volatility/, 'vix_prev'], [/gamma|gex/, 'gex_prev'], [/dark[- ]?pool|dix/, 'dix_prev'], [/week ?day|day of (the )?week/, 'dow'], [/month/, 'month'], [/streaks?/, 'streak'], [/first hour/, 'ib_ret_atr'], [/first (30|thirty)[- ]?min\w*/, 'or30_ret_atr'], [/economic (news|releases?)|news/, 'ev_any'], [/expir\w*|opex/, 'opex_week']];
const BYS = [[/\b(by|each|every|per|which|what|best|worst|across|between) (day of the week|week ?days?|days? of (the )?week)\b|\bweekdays?\b|\bdays? of the week\b|\bwhich day\b/, 'dow'], [/\b(by|each|every|per|which|what|best|worst|across|between) (calendar )?months?\b|\bseasonal\w*\b/, 'month'], [/\b(by|each|every|per|which|across|between) years?\b|\byear by year\b|\bover the years\b|\bover time\b|\bchanged?\b[^?.]{0,14}\btime\b/, '_year'], [/\bby (volatility|vix)\b/, 'vix_prev']];

function period(t, T) {
  const last = T.last || '2026-12-31', y = +last.slice(0, 4), back = (m) => { const d = new Date(last + 'T00:00:00Z'); d.setUTCMonth(d.getUTCMonth() - m); return d.toISOString().slice(0, 10); };
  let m;
  if ((m = /\b(?:between|from) (20\d\d) (?:and|to|until|through) (20\d\d)\b/.exec(t))) return { from: m[1] + '-01-01', to: m[2] + '-12-31' };
  if ((m = /\b(?:since|from|after) (20\d\d)\b/.exec(t))) return { from: m[1] + '-01-01' };
  if ((m = /\b(?:before|until) (20\d\d)\b/.exec(t))) return { to: (m[1] - 1) + '-12-31' };
  if ((m = /\b(?:in|during|for) (20\d\d)\b/.exec(t))) return { from: m[1] + '-01-01', to: m[1] + '-12-31' };
  if (/\bthis year\b/.test(t)) return { from: y + '-01-01', to: y + '-12-31' };
  if (/\blast year\b/.test(t)) return { from: (y - 1) + '-01-01', to: (y - 1) + '-12-31' };
  if ((m = /\b(?:last|past) (\d+|three|six|twelve) months\b/.exec(t))) return { from: back({ three: 3, six: 6, twelve: 12 }[m[1]] || +m[1]) };
  if (/\brecent(ly)?\b|\blately\b/.test(t)) return { from: back(6) };
  return null;
}

/* ---------- what this table cannot answer ---------- */
const NEEDS = [
  [/\blunch(time)?\b(?! (?:to|until|into))/, 'The lunch hours', 'its own column (12:00 to 13:30). The table has the morning, noon to the close, and the last hour.'],
  [/\b(order ?flow|footprint|cumulative (volume )?delta|cvd|delta|absorption|exhaustion print|aggressive (buy|sell)\w*|bid[- ]ask|order book|depth|dom|microprice|liquidity replenish\w*|tick data|icebergs?|stacked imbalances?)\b/, 'Order flow', 'trade-by-trade data (every trade with its side, and the book for depth). The session table is built from 5-minute bars, which cannot show who was the aggressor.',
    'The repo\'s own order flow test (2026-12-21, 11 textbook rules, only 89 days of data): nothing looked good yet, and it waits for a full year of order flow from the PC.', 'research/foundry/orderflow'],
  [/\b(fair value gaps?|fvgs?|imbalances?)\b/, 'Fair value gaps', 'bar-by-bar tests, not one row a session.',
    'Already tested here with costs: the ICT 2022 model (raid, structure shift, entry in the fair value gap; 5-minute bars, 2026-12-21) lost in all four periods: -$384, -$413, -$978 and -$418 a month at $250 risk. A second hunt (2026-12-07) also rejected fair value gaps. No advantage found from the gap by itself.', 'docs/TESTED_AND_REJECTED.md'],
  [/\b(order blocks?|breaker( blocks?)?|mitigation)\b/, 'Order blocks', 'bar-by-bar tests, not one row a session.', 'Already tested here (Oct 2026, 84 versions on the LIT strategy, higher-timeframe order blocks included): none was good enough to adopt.', 'docs/TESTED_AND_REJECTED.md'],
  [/\b(silver bullet|ict 2022|ict|smart money( concepts?)?|market structure shifts?|displacement|premium and discount)\b/, 'ICT models', 'bar-by-bar tests, not one row a session.', 'Already tested here with costs (2026-12-21, 60 versions): Silver Bullet 10-11 on 5-minute bars lost in all four periods (-$60, -$312, -$229, -$131 a month at $250 risk). The 2022 model and the Judas swing lost too.', 'docs/TESTED_AND_REJECTED.md'],
  [/\b(vwap)\b/, 'VWAP', 'bar-by-bar tests, not one row a session.', 'Already tested here with costs (2026-12-21): fading the 2-deviation VWAP band had a profit factor of 0.72 / 0.71 / 0.57 (2021-25 / Jan-Jun 2026 / Jul-Oct 2026), then 1.5 in the newest two months. Rejected.', 'docs/TESTED_AND_REJECTED.md'],
  [/\b(value area|volume profile|market profile|point of control|poc|volume nodes?|single prints?)\b/, 'Volume profile', 'volume at each price. The table has one row a session.', 'One version was tested here (2026-11-30, the 80% value-area rule): profit factor 1.5 in 2021-25, but 0.93 and 0.72 in 2026. Rejected.', 'docs/TESTED_AND_REJECTED.md'],
  [/\b(yields?|treasur\w*|interest rates?|bonds?|10[- ]year)\b/, 'Interest rates', 'a daily Treasury yield file. It is free from the Federal Reserve, but it is not in the table yet.'],
  [/\b(semiconductors?|smh|sox|nvidia|nvda|apple|microsoft|tech(nology)? stocks?|magnificent|qqq|earnings)\b/, 'Tech stocks and earnings', 'stock prices and an earnings calendar. This hub is futures-only so far.'],
  [/\b(ym|rty|russell|dow jones|breadth|advance[- ]decline|nyse tick)\b/, 'Other indexes and breadth', 'YM, RTY or breadth history. Only ES is here, from April 2025.'],
  [/\b(options? flow|put[- ]call|open interest|cot|commitment of traders|positioning)\b/, 'Positioning', 'options flow or the weekly CFTC report. The table only has dealer gamma and dark-pool share, one number a day.'],
  [/\b(speech|speeches|powell|tariffs?|election|war|headlines?|gdp|pce)\b/, 'That kind of news', 'a dated list of those events. The table knows CPI, PPI, jobs reports and Fed decisions.'],
  [/\b(bitcoin|btc|crypto|gold|oil|euro|forex)\b/, 'Another market', 'that market\'s history. This hub studies NQ.'],
  [/\b(1|one|2|two|3|three|5|five|ten|10|15)[- ]?(minute|min|m) (candles?|bars?|charts?)\b|\b(engulfing|doji|hammer|pin bars?|rsi|macd|bollinger|moving average cross\w*|ema)\b/, 'Candle and indicator patterns', 'bar-by-bar tests. The table has one row a session, with the opening 5, 15, 30 and 60 minutes.'],
];

/* ---------- questions about the research itself ---------- */
const META = [
  ['trade', /\bshould i (buy|sell|short|long|trade|enter|take|arm)\b|\b(buy|sell|short) (now|today|here)\b|\bplace (a |an )?(trade|order)\b|\bwhat should i trade\b/],
  ['price', /\b(current|live|right now|latest) (nq )?(price|quote)\b|\b(price|quote) (of nq )?(right )?now\b|\bwhere is nq (trading|now)\b/],
  ['similar', /\b(resembl\w*|similar|look(s|ed)? like|comparable|closest (days?|sessions?)|like today)\b/],
  ['overnight', /\b(discover|learn|find|found|happen|new|did you do)\w*\b[^?.]{0,20}\b(overnight|last night|since my last|today|yesterday)\b(?!.*\b(high|low|range|es)\b)|\bwhat'?s new\b/],
  ['week', /\b(most interesting|best|biggest)\b[^?.]{0,40}\b(week|learned|learnt|discovery|finding|found)\b|\bthis week\b[^?.]{0,20}\blearn\w*/],
  ['disprove', /\b(disprove|attack|challenge|debunk|falsify|break)\b[^?.]{0,30}\b(finding|edge|strategy|result|conclusion|this|it|that)\b|\bskeptic\b|\bprove (yourself|your ?self|me|us|it|that) wrong\b/],
  ['losing', /\b(edges?|strateg\w*|setups?)\b[^?.]{0,16}\b(dying|dead|dies)\b|\b(losing|lost|lose|fading|degrad\w*|decay\w*|deteriorat\w*|stopped working)\b[^?.]{0,24}\b(advantage|edge|power|working)?\b.*|\bno longer work\w*/],
  ['strongest', /\b(strongest|best|most) (supported |supporting |proven |performing |tested )?(evidence|strateg\w*|finding|edge)\b|\b(strategy|finding|edge)\b[^?.]{0,30}\b(strongest|most|best)\b/],
  ['unexplained', /\b(unable to|can'?t|cannot|not able to|don'?t) (you )?(explain|understand)\b|\bunexplained\b|\banomal\w*\b|\bmysteri\w*\b/],
  ['overlook', /\b(overlook\w*|missing|missed|blind spots?|not (yet )?(tested|looked|studied)|untested)\b/],
  ['novel', /\b(discover|invent|create|find|come up with|generate|give me|suggest)\b[^?.]{0,30}\b(new|never|original|novel|untested)\b|\bnever (been )?(investigated|tested|tried)\b|\bnew (strategy|idea|hypothesis)\b|\bsurprise me\b/],
  ['momfail', /\bmomentum\b[^?.]{0,24}\b(fail\w*|do(es)? not work|doesn'?t work|stop\w*|lose\w*)\b/],
  ['predictable', /\b(un)?predictable\b/],
  ['precede', /\b(precede\w*|before|lead(s|ing)? (up )?to|predict\w*|conditions? (commonly|usually|often)?|distinguish\w*|cause\w*|warn\w*|signals?)\b/],
  ['avoid', /\b(avoid\w*|stay out|sit out|not trade|skip)\b/],
  ['regime', /\bregimes?\b|\bmarket (environment|condition)s?\b(?! (commonly|usually))/],
  ['queue', /\b(queue|working on|investigating|next (experiments?|tests?)|running now)\b/],
  ['rejected', /\b(reject\w*|disproven|failed (ideas?|strateg\w*|hypothes\w*)|does ?n'?t work|not work|no (measurable )?(advantage|edge))\b/],
  ['count', /\bhow (many|much)\b[^?.]{0,24}\b(experiments?|tests?|strateg\w*|ideas?|data|sessions|history)\b/],
  ['papers', /\b(papers?|academic|research inbox|arxiv|studies|literature)\b/],
  ['briefing', /\b(briefing|brief me|morning report|prepare me)\b/],
  ['day', /\bwhat happened on\b|\bshow me (20\d\d-\d\d-\d\d)\b/],
  ['help', /^(help|what can (you|i) (do|ask))/],
];

const clean = (s) => String(s || '').toLowerCase().replace(/[\u2018\u2019]/g, "'").replace(/[^\w\s.%'<>:$&?-]/g, ' ').replace(/\s+/g, ' ').trim();
const flat = (a) => a.reduce((x, y) => x.concat(y), []);

/** the experiment a question describes, or null. note = what was read differently from the words */
export function toSpec(text, T) {
  let t = clean(text); const notes = [], where = []; let by = null, outcome = null, smt = '';
  const has = (f) => f[0] === '_' || T.cols.indexOf(f) >= 0, span = period(t, T), full = t;
  t = t.replace(/\b(since|from|between|in|before|until|during|for|after) 20\d\d( (and|to|until|through) 20\d\d)?\b/g, ' ');
  // "does A affect B"
  const rel = /\b(?:does|do|is|how does|how do|whether|did|has)?\b(.*?)\b(affects?|influences?|matters?|changes?|predicts?|related? to|relationship|correlat\w*|impacts?|depends? on|drives?|between)\b(.*)/.exec(t);
  if (rel) {
    let a = rel[1], b = rel[3];
    if (/depend/.test(rel[2])) [a, b] = [b, a];
    if (/relationship|between|correlat/.test(rel[2])) { const p = b.replace(/^.*?between /, '').split(/\band\b|\bwith\b/); if (p.length > 1) { a = p[0]; b = p.slice(1).join(' and '); } }
    if (/matter/.test(rel[2]) && !/\w{4}/.test(b.replace(/\b(for|the|to|in)\b/g, ''))) b = 'range';
    const n = NOUN.find(([rx, f]) => rx.test(a) && has(f));
    if (n) { const o = OUT.find(([rx]) => rx.test(b)); by = n[1]; outcome = o ? o[1](o[0].exec(b), b) : O('ret_atr', 'mean'); if (outcome.f === by) outcome = O('ret_atr', 'mean'); t = b; }
  }
  if (!by) for (const [rx, f] of BYS) if (rx.test(t) && has(f)) { by = f; t = t.replace(rx, ' '); break; }
  if (!outcome) {
    // an outcome noun that also reads like a condition ("do gaps fill") goes first
    for (const [rx, fn, first] of OUT) if (first && rx.test(t)) { outcome = fn(rx.exec(t), full); const m = rx.exec(t); t = outcome.f === 'gap_filled' ? t.replace(m[0], m[0].replace(/\b(fill\w*|filled|close[sd]?)\b/g, ' ')) : t.replace(m[0], ' '); break; }
    // "X when Y": the outcome is outside the condition's words
    const nth = /\b(after|following) (a |an |the )?trend/.test(t);
    for (const [rx, fn, tag] of COND) { const m = rx.exec(t); if (!m) continue; const c = fn(m, T); if (!c.every((k) => has(k.f)) || c.some((k) => where.some((z) => z.f === k.f))) continue; where.push(...c); if (tag) smt = tag; t = t.slice(0, m.index) + ' ' + t.slice(m.index + m[0].length); }
    if (nth) t = t.replace(/trend/g, ' ');
    const days = Object.keys(DOW).filter((d) => new RegExp(`\\b${d}s?\\b`).test(t)), mons = MON.filter((d) => new RegExp(d === 'may' || d === 'march' ? `\\b(in|every|each|during) ${d}\\b` : `\\b${d}s?\\b`).test(t));
    if (days.length) { where.push(days.length > 1 ? w('dow', 'in', days.map((d) => DOW[d])) : w('dow', '==', DOW[days[0]])); }
    if (mons.length) where.push(mons.length > 1 ? w('month', 'in', mons.map((d) => MON.indexOf(d) + 1)) : w('month', '==', MON.indexOf(mons[0]) + 1));
    if (!outcome) for (const [rx, fn] of OUT) { const m = rx.exec(t); if (m) { outcome = fn(m, full); if (outcome.f !== 'ret_atr' && /\b(when|what time)\b/.test(m[0])) notes.push('Times are minutes after 09:30 New York time.'); break; } }
  }
  if (!outcome && !where.length && !by) return null;
  if (!outcome) outcome = O('ret_atr', 'mean');
  if (outcome.f === 'gap_filled') for (const c of where) if (c.f === 'gap_atr' && Math.abs(c.v) === 0.1) c.v = Math.sign(c.v) * 0.05;
  if (!has(outcome.f)) return null;
  const spec = { id: null, q: String(text).trim().slice(0, 200), where, outcome }; if (by) spec.by = by;
  if (span) Object.assign(spec, span);
  // a condition that is only known later: measure the part of the day still ahead
  const late = where.concat(by ? [w(by)] : []).map((c) => knownAt(T, c.f)).filter((k) => k > startOf(outcome.f)).sort().pop();
  if (late) {
    if (DIRS.indexOf(outcome.f) >= 0) {
      const k = Object.keys(DIR).sort().find((h) => h >= late);
      if (k && has(DIR[k].f)) { spec.outcome = outcome.stat === 'prob' ? O(DIR[k].f, 'prob', '>', 0) : DIR[k]; notes.push(`That is only known at ${late}, so the answer measures from ${k} to the close, not the whole day.`); }
    }
    if (leaks(T, spec).length) notes.push('Part of this is only known while the day is running, so it describes the same day. It is not a signal.');
  }
  if (smt === 'smt') notes.push('The closest test this data allows: overnight NQ took yesterday\'s cash high (or low) and ES did not take its own. ES\'s own overnight high is not in the table.');
  if (smt === 'smt2') notes.push('Read as: overnight, exactly one of NQ and ES took its own prior-day high or low.');
  spec.notes = notes;
  return spec;
}

export function parse(text, T) {
  const t = clean(text), meta = META.find(([, rx]) => rx.test(t)), need = NEEDS.find(([rx]) => rx.test(t));
  if (!t) return { kind: 'help' };
  const date = /\b(20\d\d-\d\d-\d\d)\b/.exec(t);
  if (meta && ['trade', 'price', 'help'].indexOf(meta[0]) >= 0) return { kind: meta[0] };
  if (meta && meta[0] === 'similar') return { kind: 'similar', date: date && date[1] };
  if (date) return { kind: 'day', date: date[1] };
  if (need && !(/\bes\b/.test(t) && /\bsmt\b/.test(t))) return { kind: 'needs', need };
  if (meta && ['precede', 'avoid', 'predictable', 'momfail', 'regime'].indexOf(meta[0]) < 0) return { kind: meta[0] };
  if (meta && meta[0] !== 'regime') {
    const spec = toSpec(text, T);
    if (meta[0] === 'momfail') return { kind: 'momfail' };
    if (meta[0] === 'avoid' || meta[0] === 'predictable') return { kind: meta[0] };
    // "what precedes / predicts X" with no condition named = search all of them
    if (/\b(what|which|when|conditions?|characteristics?|behaviou?r)\b/.test(t) && spec && !spec.by && !spec.where.length) return { kind: 'scan', outcome: spec.outcome };
    if (spec) return { kind: 'exp', spec };
  }
  if (meta && meta[0] === 'regime') return { kind: 'regime' };
  const spec = toSpec(text, T);
  return spec ? { kind: 'exp', spec } : { kind: 'unknown' };
}

/* ---------- numbers and sentences ---------- */
const lab = (T, f) => (f === '_year' ? 'Year' : f === '_month' ? 'Month' : f === '_dow' || f === 'dow' ? 'Weekday' : (T.feats[f] || { label: f }).label);
const isFlag = (T, f) => (T.feats[f] || {}).unit === '0/1';
const f2 = (x) => { const a = Math.abs(x); return (x < 0 ? '-' : '') + (a >= 100 ? Math.round(a).toLocaleString('en-US') : a >= 10 ? a.toFixed(1) : a.toFixed(2)); };
export function fmt(T, o, v, signed) {
  if (v == null) return 'not known';
  const s = signed && v > 0 ? '+' : '';
  if (o.stat === 'prob') return s + (v * 100).toFixed(1) + (signed ? ' percentage points' : '%');
  if (o.f === 'hi_min' || o.f === 'lo_min' || o.f === 'brk_min') { if (signed) return s + Math.round(v) + ' minutes'; const m = 570 + Math.round(v); return `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')} ET`; }
  const u = (T.feats[o.f] || {}).unit || '';
  return s + f2(v) + (u === '%' ? '%' : /^0-1$|ratio/.test(u) ? '' : u === 'ATR' ? ' ATR' : u ? ' ' + u.replace('% a year', '% a year') : '');
}
const DN = ['', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
export function sayCond(T, c) {
  const l = lab(T, c.f), v = (x) => (c.f === 'dow' || c.f === '_dow' ? DN[x] : c.f === 'month' || c.f === '_month' ? MON[x - 1][0].toUpperCase() + MON[x - 1].slice(1) : x);
  const M = { 'smt_on|==|1': 'only one of NQ and ES took its prior high overnight', 'smt_on|==|-1': 'only one of NQ and ES took its prior low overnight', 'smt_on|in|-1,1': 'NQ and ES disagreed at yesterday\'s range overnight', 'open_vs_prev|==|1': 'opened above yesterday\'s high', 'open_vs_prev|==|-1': 'opened below yesterday\'s low', 'open_vs_prev|==|0': 'opened inside yesterday\'s range', 'ldn_sweep|==|1': 'London took only the Asia high', 'ldn_sweep|==|-1': 'London took only the Asia low', 'ldn_sweep|in|-1,1,2': 'London took a side of the Asia range', 'or30_ret_atr|>|0': 'first 30 minutes up', 'or30_ret_atr|<|0': 'first 30 minutes down', 'ib_ret_atr|>|0': 'first hour up', 'ib_ret_atr|<|0': 'first hour down' }[`${c.f}|${c.op}|${c.v}`];
  if (M) return M;
  if (c.op === 'in') return c.v.map(v).join(' or ');
  if (c.op === '==') return isFlag(T, c.f) ? (c.v ? l : 'not: ' + l) : c.f === 'dow' || c.f === 'month' ? v(c.v) : `${l} is ${v(c.v)}`;
  const u = (T.feats[c.f] || {}).unit; return `${l} ${{ '>': 'above', '<': 'below', '>=': 'at least', '<=': 'at most' }[c.op]} ${c.v}${u === '%' ? '%' : u === 'ATR' ? ' ATR' : ''}`;
}
const low = (t) => (/^[A-Z][a-z]/.test(t) && !/^(London|Asia|Realized)/.test(t) ? t[0].toLowerCase() + t.slice(1) : t);
/** 'at least 1 and at most 2' of the same thing reads as 'between 1 and 2' */
function sayWhere(T, W) {
  const out = [], done = new Set();
  W.forEach((c, i) => { if (done.has(i)) return; const j = W.findIndex((d, k) => k > i && d.f === c.f && /^>/.test(c.op) && /^</.test(d.op)); if (j > 0) { done.add(j); out.push(`${low(lab(T, c.f))} is between ${c.v} and ${W[j].v}`); } else out.push(low(sayCond(T, c))); });
  return out.join(' and ');
}
export const sayOut = (T, o) => (o.stat === 'prob' ? (isFlag(T, o.f) ? `Chance of: ${lab(T, o.f)}` : `Chance that "${lab(T, o.f)}" is ${{ '>': 'above', '<': 'below', '>=': 'at least', '<=': 'at most', '==': '' }[o.op]} ${o.v}`) : `${lab(T, o.f)}${o.stat === 'median' ? ' (middle)' : ''}`);
export const sayQ = (T, s) => `${sayOut(T, s.outcome)}${(s.where || []).length ? ' when ' + sayWhere(T, s.where) : ''}${s.by ? ', by ' + low(lab(T, s.by)) : ''}`;
export const groupLabel = (T, by, g) => (g.lo !== undefined ? `${f2(g.lo)} to ${f2(g.hi)}` : by === 'dow' || by === '_dow' ? DN[g.v] : by === 'month' || by === '_month' ? MON[g.v - 1].slice(0, 3).replace(/^./, (c) => c.toUpperCase()) : isFlag(T, by) ? (g.v ? 'yes' : 'no') : String(g.v));
export const odds = (p) => (p == null ? '' : p <= 0.0006 ? 'less than 1 time in 1,000' : p > 0.5 ? 'more often than not' : `about 1 time in ${Math.max(2, Math.round(1 / p)).toLocaleString('en-US')}`);
const VERDICT = { 'holds up': 'It holds up in this test.', weak: 'Weak: it could still be luck.', 'no edge': 'No real difference found.', 'too few': 'Too few sessions to say.', describe: 'This is a plain fact about the past. Nothing was compared.' };

/** what one MNQ would have made on the chosen sessions, points at each day's own ATR; only for outcomes that are a price move */
const MOVE = { ret_atr: 1, rest1000_atr: 1, rest1030_atr: 1, pm_ret_atr: 1, last_hr_atr: 1, mom30_atr: 1, mom60_atr: 1, gapgo_atr: 1, follow_atr: 1 };
export function dollars(T, spec) {
  if (!MOVE[spec.outcome.f] || T.cols.indexOf('atr14_pts') < 0) return null;
  const P = pick(T, { ...spec, outcome: { f: spec.outcome.f, stat: 'mean' } }), g = getter(T, 'atr14_pts'); let s = 0, n = 0, win = 0;
  P.rows.forEach((r, i) => { const a = g(r); if (P.sel[i] && a != null) { const d = P.x[i] * a * 2; s += d; n++; if (d > 0) win++; } });
  return n ? { gross: s / n, net: s / n - (s < 0 ? -COST_MNQ : COST_MNQ), n, win: win / n } : null;
}

const L = (k, t) => ({ k, t });
export function explain(T, spec, r, extra) {
  const o = spec.outcome, lines = [], cond = (spec.where || []).length > 0; let title;
  const span = `${spec.from || (T.rows[0] || [''])[0]} to ${spec.to && spec.to < T.last ? spec.to : T.last}`;
  if (!r.n) return { title: 'No session matches that.', lines: [L('unknown', `0 of ${r.base.n.toLocaleString('en-US')} sessions met every condition. A looser condition may work.`)] };
  if (cond) {
    title = `${fmt(T, o, r.val)} against ${fmt(T, o, r.base.val)} on all days. ${VERDICT[r.verdict]}`;
    lines.push(L('fact', `${r.n.toLocaleString('en-US')} of ${r.base.n.toLocaleString('en-US')} sessions matched (${span}). ${sayOut(T, o).replace(/^./, (c) => c.toUpperCase())}.`));
    if (r.verdict !== 'too few') lines.push(L('fact', `Difference: ${fmt(T, o, r.diff, true)}. Random days do this ${odds(Math.max(r.p, r.pShift))}${r.pShift > r.p * 3 && r.pShift > 0.05 ? ', once streaks of similar days are kept together' : ''}.`));
    if (r.years.length > 1) { const y = r.years.filter((k) => k.n >= 5), s = y.filter((k) => (k.val - k.base) * r.diff > 0).length; if (y.length) lines.push(L('fact', `Same direction in ${s} of ${y.length} years with 5 or more matches.`)); }
  } else if (spec.by && r.groups) {
    const g = r.groups.filter((k) => k.n >= 10).sort((a, b) => b.val - a.val);
    if (g.length > 1) { title = `Highest: ${groupLabel(T, spec.by, g[0])} (${fmt(T, o, g[0].val)}). Lowest: ${groupLabel(T, spec.by, g[g.length - 1])} (${fmt(T, o, g[g.length - 1].val)}). ${VERDICT[r.verdict]}`; } else title = `${fmt(T, o, r.val)}. ${VERDICT[r.verdict]}`;
    lines.push(L('fact', `${r.n.toLocaleString('en-US')} sessions, ${span}, split by ${lab(T, spec.by)}. ${sayOut(T, o).replace(/^./, (c) => c.toUpperCase())}. All together: ${fmt(T, o, r.val)}.`));
    if (r.pBy != null) lines.push(L('fact', `With the days shuffled at random, the groups differ this much ${odds(r.pBy)}.`));
  } else {
    title = `${fmt(T, o, r.val)}, over ${r.n.toLocaleString('en-US')} sessions.`;
    lines.push(L('fact', `${sayOut(T, o).replace(/^./, (c) => c.toUpperCase())}, ${span}.`));
  }
  if (r.ci) lines.push(L('estimate', `The true number is likely between ${fmt(T, o, r.ci[0])} and ${fmt(T, o, r.ci[1])} (95% range).`));
  const d = cond && r.n >= 30 ? dollars(T, spec) : null;
  if (d && !leaks(T, spec).length) lines.push(L('estimate', `On one MNQ, at each day's own size, that is ${d.gross < 0 ? '-' : ''}$${Math.abs(d.gross).toFixed(0)} a session before costs, about $${COST_MNQ.toFixed(2)} in costs. No stop, no sizing: a tendency, not a strategy.`));
  if (/^ATR$/.test((T.feats[o.f] || {}).unit) && T.cols.indexOf('atr14_pts') > 0) { const a = T.rows[T.rows.length - 1][T.cols.indexOf('atr14_pts')]; if (a) lines.push(L('fact', `1 ATR is one normal day's range. Right now that is about ${Math.round(a).toLocaleString('en-US')} NQ points.`)); }
  for (const n of spec.notes || []) lines.push(L('idea', n));
  if (extra && extra.fresh) lines.push(extra.fresh);
  if (extra && extra.tries > 1) lines.push(L('unknown', `${extra.tries.toLocaleString('en-US')} tests have run on this phone. With that many, about ${Math.max(1, Math.round(extra.tries / 20))} look good by luck alone.`));
  if (cond && r.n >= 30 && r.n < 100) lines.push(L('unknown', `${r.n} sessions is a small group. One odd month can move it.`));
  return { title, lines };
}

/** every test that compares something stops at June 2026, unless the question names its own dates */
export const std = (T, spec) => (spec.from || spec.to || spec.by === '_year' || T.last < HOLD_FROM || !((spec.where || []).length || spec.by) ? { ...spec } : { ...spec, to: TEST_TO });

/* ---------- a question of his: tested to Jun 2026, the newest months looked at once ---------- */
export function test(T, spec) {
  const compared = (spec.where || []).length > 0, s = std(T, spec), asked = !!spec.from || (!!spec.to && spec.to !== TEST_TO);
  const result = run(T, s); let fresh = null, held = null;
  if (s.to === TEST_TO && !asked && compared) {
    held = run(T, { ...spec, from: HOLD_FROM, to: undefined });
    const same = held.n && held.diff * result.diff > 0;
    fresh = held.n >= 5 ? L('fact', `Kept-back check, July 2026 on: ${fmt(T, s.outcome, held.val)} against ${fmt(T, s.outcome, held.base.val)} in ${held.n} sessions: ${same ? 'the same direction' : 'the other direction'}.`) : L('unknown', `Only ${held.n} matching sessions since July 2026, too few for the kept-back check.`);
  }
  return { spec: s, result, held, fresh };
}

/* ---------- searching every condition for one outcome ---------- */
export function conditions(T, before) {
  const out = [];
  for (const f of T.cols.slice(1)) {
    const F = T.feats[f]; if (!F || F.role !== 'context' || F.knownAt > before || /^(gap_pct|prev_rth_ret_atr|atr14_pts|tdm|tdm_left|month|half_day|ev_any)$/.test(f)) continue;
    if (F.unit === '0/1') out.push(w(f, '==', 1));
    else if (f === 'dow') for (let k = 1; k < 6; k++) out.push(w(f, '==', k));
    else if (/^-1/.test(F.unit)) { out.push(w(f, '==', 1), w(f, '==', -1)); } else { out.push(w(f, '>=', q(T, f, 0.8)), w(f, '<=', q(T, f, 0.2))); }
  }
  return out;
}
export function scan(T, outcome, opts) {
  const before = (opts && opts.before) || startOf(outcome.f), all = [];
  for (const c of conditions(T, before)) { const spec = { id: null, where: [c], outcome, to: TEST_TO }; spec.q = sayQ(T, spec); const r = run(T, spec, { draws: 400 }); if (r.n >= 30 && r.base.n - r.n >= 30) all.push({ spec, r, p: Math.max(r.p, r.pShift) }); }
  const m = all.length;
  // the few best again with every draw, then Holm over ALL of them
  all.sort((a, b) => a.p - b.p || Math.abs(b.r.diff) - Math.abs(a.r.diff));
  all.slice(0, 12).forEach((a) => { a.r = run(T, a.spec, { draws: 20000 }); a.p = Math.max(a.r.p, a.r.pShift); });
  const top = all.slice(0, 12).sort((a, b) => a.p - b.p || Math.abs(b.r.diff) - Math.abs(a.r.diff)); let ok = true;
  top.forEach((a, i) => { ok = ok && a.p * (m - i) < 0.05; a.holm = ok; });
  return { tries: m, items: top, before };
}
const scanTable = (T, S) => ({ head: ['Known before', 'This happens', 'All days', 'Sessions', 'By luck'], rows: S.items.slice(0, 8).map((a) => [sayCond(T, a.spec.where[0]), fmt(T, a.spec.outcome, a.r.val), fmt(T, a.spec.outcome, a.r.base.val), String(a.r.n), odds(a.p)]), specs: S.items.slice(0, 8).map((a) => a.spec) });

/* ---------- days like this one: only sessions before it, only what was known at its open ---------- */
const NEAR = ['on_rng_atr', 'on_ret_atr', 'gap_atr', 'open_loc', 'open_vs_prev', 'prev_rth_ret_atr', 'prev_rng_atr', 'prev_close_loc', 'vix_prev', 'vix_chg', 'rng5_20', 'sma20_atr', 'on_vol_rel', 'ev_cpi', 'ev_nfp', 'ev_fomc'];
export function similar(T, date, k) {
  const fs = NEAR.filter((f) => T.cols.indexOf(f) >= 0), at = fs.map((f) => T.cols.indexOf(f)), me = date ? T.rows.find((r) => r[0] === date) : T.rows[T.rows.length - 1];
  if (!me) return null;
  const past = T.rows.filter((r) => r[0] < me[0]); if (past.length < 100) return { date: me[0], few: past.length };
  const sd = at.map((i) => { const a = past.map((r) => r[i]).filter((v) => v != null), m = a.reduce((x, y) => x + y, 0) / a.length; return Math.sqrt(a.reduce((x, y) => x + (y - m) ** 2, 0) / a.length) || 1; });
  const d = past.map((r) => { let s = 0, n = 0; at.forEach((i, j) => { if (r[i] != null && me[i] != null) { s += ((r[i] - me[i]) / sd[j]) ** 2; n++; } }); return { r, d: n >= fs.length * 0.6 ? Math.sqrt(s / n) : Infinity }; }).sort((a, b) => a.d - b.d).slice(0, k || 20);
  return { date: me[0], me, near: d, used: fs };
}

/* ---------- attacks on a finding ---------- */
export function attack(T, spec) {
  const base = { ...spec, to: spec.to || TEST_TO }, r = run(T, base, { draws: 5000 }), hits = [], sgnOf = Math.sign(r.diff), o = spec.outcome;
  const add = (name, ok, t) => hits.push({ name, ok, t });
  add('Luck', Math.max(r.p, r.pShift) < 0.01, `Random days do this ${odds(r.p)}. With streaks kept together: ${odds(r.pShift)}.`);
  const mid = T.rows[Math.floor(T.rows.filter((k) => k[0] <= base.to).length / 2)][0], a = run(T, { ...base, to: mid }, { draws: 400 }), b = run(T, { ...base, from: mid }, { draws: 400 });
  add('First half and second half', a.diff * sgnOf > 0 && b.diff * sgnOf > 0, `Until ${mid}: ${fmt(T, o, a.diff, true)} (${a.n}). After: ${fmt(T, o, b.diff, true)} (${b.n}).`);
  if (o.stat === 'mean') { const m = run(T, { ...base, outcome: { ...o, stat: 'median' } }, { draws: 400 }); add('A few wild days', m.diff * sgnOf > 0, `The middle session instead of the average: ${fmt(T, o, m.diff, true)}.`); }
  if (base.where.length > 1) base.where.forEach((c, i) => { const s = run(T, { ...base, where: base.where.filter((_, j) => j !== i) }, { draws: 400 }); add('Without: ' + sayCond(T, c), Math.abs(s.diff) < Math.abs(r.diff) * 0.8 || s.diff * sgnOf <= 0, `Left over: ${fmt(T, o, s.diff, true)}. ${Math.abs(s.diff) >= Math.abs(r.diff) * 0.8 && s.diff * sgnOf > 0 ? 'This part adds nothing.' : 'This part matters.'}`); });
  const nums = base.where.findIndex((c) => typeof c.v === 'number' && c.op !== '==' && c.v);
  if (nums >= 0) { const v = [0.8, 1.2].map((k) => run(T, { ...base, where: base.where.map((c, i) => (i === nums ? { ...c, v: +(c.v * k).toFixed(3) } : c)) }, { draws: 400 })); add('A slightly different cut', v.every((x) => x.diff * sgnOf > 0), `At 0.8 and 1.2 times the cut: ${v.map((x) => fmt(T, o, x.diff, true)).join(' and ')}.`); }
  const h = run(T, { ...spec, from: HOLD_FROM, to: '9999' }, { draws: 400 }); if (h.n >= 5) add('The kept-back months', h.diff * sgnOf > 0, `July 2026 on: ${fmt(T, o, h.diff, true)} in ${h.n} sessions.`);
  const d = dollars(T, base); if (d) add('Double costs', Math.abs(d.gross) > COST_MNQ * 2, `$${d.gross.toFixed(0)} a session on one MNQ before costs, $${(COST_MNQ * 2).toFixed(2)} at double costs.`);
  if (leaks(T, base).length) add('Look-ahead', false, 'A condition is only known while the outcome is already running.');
  return { r, hits, lost: hits.filter((x) => !x.ok).length };
}

/* ---------- what to ask next ---------- */
export function followUps(T, spec, r, seen) {
  const out = [], used = (spec.where || []).map((c) => c.f), S = startOf(spec.outcome.f), base = { id: null, where: spec.where || [], outcome: spec.outcome };
  const push = (s) => { s.q = sayQ(T, s); if (leaks(T, s).length && !leaks(T, base).length) return; if (seen && seen.has(hash(std(T, s)))) return; if (!out.some((x) => hash(x.spec) === hash(s))) out.push({ q: s.q, spec: s }); };
  if (spec.by) { if (r.groups) { const g = r.groups.filter((k) => k.n >= 30).sort((a, b) => b.val - a.val)[0]; if (g && g.lo === undefined && typeof g.v === 'number') push({ ...base, where: base.where.concat([w(spec.by, '==', g.v)]) }); else if (g && g.lo !== undefined) push({ ...base, where: base.where.concat(g.v === 0 ? [w(spec.by, '<=', +g.hi.toFixed(3))] : g.v === 4 ? [w(spec.by, '>=', +g.lo.toFixed(3))] : [w(spec.by, '>=', +g.lo.toFixed(3)), w(spec.by, '<=', +g.hi.toFixed(3))]) }); } }
  if (base.where.length) push({ ...base, by: '_year' });
  if (base.where.length === 1 && base.where[0].op !== 'in') { const c = base.where[0]; if (c.op === '>=' && typeof c.v === 'number') push({ ...base, where: [w(c.f, '<=', q(T, c.f, 0.2))] }); if (c.op === '<=') push({ ...base, where: [w(c.f, '>=', q(T, c.f, 0.8))] }); }
  for (const f of ['vix_prev', 'ev_any', 'dow', 'prev_ret_pct', 'on_vol_rel', 'open_loc', 'smt_on', 'or30_ret_atr']) { if (out.length >= 4) break; if (used.indexOf(f) < 0 && f !== spec.by && T.cols.indexOf(f) >= 0 && knownAt(T, f) <= S) push({ ...base, by: f }); }
  if (r && r.verdict !== 'no edge' && base.where.length && spec.outcome.f !== 'rth_rng_atr') push({ ...base, outcome: O('rth_rng_atr', 'mean') });
  return out.slice(0, 4);
}

/* ---------- a test nobody ran yet ---------- */
export function novel(T, seen, seed) {
  const C = conditions(T, '09:30'); let a = (seed || 1) >>> 0; const rnd = () => { a = (Math.imul(a, 1664525) + 1013904223) >>> 0; return a / 4294967296; };
  const outs = [O('ret_atr', 'mean'), O('mom30_atr', 'mean'), O('gapgo_atr', 'mean'), O('trend_day', 'prob', '==', 1), O('rest1000_atr', 'mean'), O('brk_ok', 'prob', '==', 1)];
  for (let i = 0; i < 400; i++) {
    const x = C[Math.floor(rnd() * C.length)], y = C[Math.floor(rnd() * C.length)], z = outs[Math.floor(rnd() * outs.length)]; if (x.f === y.f || T.cols.indexOf(z.f) < 0) continue;
    const s = { id: null, where: [x, y], outcome: z, to: TEST_TO }; s.q = sayQ(T, s); if (seen && seen.has(hash(s))) continue;
    const P = pick(T, s), n = P.sel.filter(Boolean).length; if (n >= 40) return s;
  }
  return null;
}

/* ---------- answers from the research files ---------- */
const arr = (d, ...ks) => { if (!d) return []; if (Array.isArray(d)) return d; for (const k of ks) if (Array.isArray(d[k])) return d[k]; return []; };
const txt = (x) => (typeof x === 'string' ? x : x && typeof x === 'object' ? x.text || x.title || x.why || x.name || x.q || x.summary || x.line || '' : '');
const cut = (s, n) => { s = String(s || '').replace(/\s+/g, ' ').trim(); return s.length > n ? s.slice(0, n - 3).replace(/\s\S*$/, '') + '...' : s; };
const when = (x) => String((x && (x.at || x.date || x.t)) || '');
const verdictOf = (x) => String((x && (x.verdict || (x.result && x.result.verdict) || x.status)) || '');
const pOf = (x) => { const r = (x && x.result) || x || {}, a = [r.p, r.pShift].filter((v) => typeof v === 'number'); return a.length ? Math.max(...a) : r.pBy != null ? r.pBy : 1; };
const strat = (s) => { const k = s.stats || {}, b = []; for (const [n, f] of [['n', (v) => `${v} trades`], ['trades', (v) => `${v} trades`], ['pf', (v) => `profit factor ${(+v).toFixed(2)}`], ['net', (v) => `$${Math.round(v).toLocaleString('en-US')} net`]]) if (typeof k[n] === 'number') b.push(f(k[n])); return `${s.name || s.id}: ${s.status || 'no status'}${b.length ? ' (' + b.join(', ') + ')' : ''}.${s.why ? ' ' + cut(txt(s.why), 180) : ''}`; };
const RANK = ['Out-of-Sample Supported', 'Forward Testing', 'Promising', 'Under Review', 'Backtesting', 'Researching', 'Inconclusive'];
export function strongest(ctx) {
  const items = arr(ctx.data && ctx.data.strategies, 'items', 'strategies');
  for (const st of RANK) { const a = items.filter((s) => String(s.status).toLowerCase() === st.toLowerCase()); if (a.length) return a; }
  return [];
}
const best = (ctx) => (ctx.mem || []).filter((e) => e.spec && e.result && (e.spec.where || []).length && e.result.verdict === 'holds up' && !leaks(ctx.T, e.spec).length).sort((a, b) => pOf(a) - pOf(b));

function expReply(ctx, spec0) {
  const T = ctx.T, { spec, result, held, fresh } = test(T, spec0), e = explain(T, spec, result, { fresh, tries: ctx.tries || (ctx.mem || []).length });
  return { kind: 'exp', title: e.title, lines: e.lines, spec, result, held, chart: spec.by ? 'groups' : 'years', follow: followUps(T, spec, result, ctx.hashes), dates: result.n && (spec.where || []).length ? pick(T, spec).dates.filter((_, i) => pick2(T, spec)[i]).slice(-8).reverse() : [], source: src(T) };
}
let P2 = null; const pick2 = (T, s) => { const h = hash(s); if (!P2 || P2.h !== h || P2.T !== T) P2 = { h, T, sel: pick(T, s).sel }; return P2.sel; };
const src = (T) => `Tested on ${T.rows.length.toLocaleString('en-US')} recorded NQ sessions, ${(T.rows[0] || [''])[0]} to ${T.last}. ${cut(T.source, 160)}`;
export const runSpec = (ctx, spec) => expReply(ctx, spec);

/* ---------- what the other pages already found out ---------- */
const bag = (s) => new Set(clean(s).replace(/[?.,']/g, '').split(' ').filter((x) => x.length > 3 && !/^(what|which|when|does|that|this|have|with|from|there|very|make|made)$/.test(x)).map((x) => x.replace(/(ing|ed|es|s|ly)$/, '')));
/** the deep study's own answer when he asks (nearly) the same question */
export function studied(text, D) {
  const a = bag(text); let best = null; if (a.size < 3) return null;
  arr(D && D.unknown, 'questions').forEach((x) => { const b = bag(x.q); let k = 0; a.forEach((w1) => { if (b.has(w1)) k++; }); const v = k / (a.size + b.size - k); if (v >= 0.6 && (!best || v > best.v)) best = { v, x }; }); return best && best.x;
}
const FAMS = [[/fvg|fair value|imbalance/, ['Fair value gap']], [/sweep|liquidity|stop hunt|smt|\bict\b|silver bullet|judas/, ['Liquidity sweep', 'Sweep then shift']], [/vwap/, ['VWAP pullback', 'Distance from VWAP']], [/opening range|\borb\b/, ['Opening range']], [/break(out|s)?\b/, ['Level break', 'Failed breakout']], [/compression|squeeze/, ['Compression']], [/momentum/, ['Time and momentum']]];
/** what the engine's strategy search did with a family of ideas, or '' */
function family(text, D) {
  const t = clean(text), f = FAMS.find(([rx]) => rx.test(t)), F = f && arr(D.queue, 'families').filter((x) => x.kind === 'strategy' && f[1].indexOf(x.family) >= 0); if (!F || !F.length) return '';
  const looks = arr(D.skeptic && D.skeptic.sealed, 'looks').filter((x) => f[1].some((n) => String(x.name).indexOf(n) === 0));
  return `The research engine tried ${F.map((x) => `${x.tries} versions of "${x.family}" (${x.good} looked good on the first years)`).join(' and ')}.${looks.length ? ` ${looks.length} went on to the sealed months: ${looks.filter((x) => x.ok).length} held.` : ''}${standing(D) === 0 ? ' Counting every try, no strategy stands yet.' : ''}`;
}
const standing = (D) => { const f = arr(D.skeptic, 'funnel'), z = f[f.length - 1]; return z && /stands/.test(z.k) ? z.n : null; };
const funnel = (D) => arr(D.skeptic, 'funnel').map((x) => `${x.n.toLocaleString('en-US')} ${x.k}`).join(', ');

export const EXAMPLES = ['What happens when NQ sweeps the overnight high while ES fails to confirm?', 'What conditions commonly precede a 100-point directional movement?', 'Find historical sessions that resemble today', 'Which day of the week has the biggest range?', 'How often do gaps up fill?', 'Do fair value gaps actually provide an advantage?', 'Does the first hour predict the rest of the day?', 'Try to disprove our strongest finding', 'What have we been overlooking?', 'Discover a strategy that has never been investigated'];

export function answer(text, ctx) {
  const D = ctx.data || {}, same = ctx.spec ? null : arr(D.inbox, 'items').find((x) => x.idea && clean(x.idea.text) === clean(text));
  // an idea card from the inbox: its own test, or what it waits for
  if (same && same.idea.spec) { const s = vet(ctx.T, { ...same.idea.spec, q: same.idea.text }); if (s) { const r = answer0(text, { ...ctx, spec: s }); r.lines.unshift(L('idea', `A rough stand-in for: ${cut(same.title, 140)} (${same.source}, ${same.published}).`)); return r; } }
  if (same && same.idea.needs) return { kind: 'needs', title: 'This idea waits for data.', lines: [L('idea', `From: ${cut(same.title, 140)} (${same.source}, ${same.published}).`), L('unknown', `To test it here, this needs ${same.idea.needs}`)], follow: [], source: same.url, needs: same.idea.needs };
  const r = answer0(text, ctx), k = ctx.spec ? null : studied(text, D), fam = ctx.spec ? '' : family(text, D);
  if (fam) r.lines.splice(1, 0, L('fact', fam));
  if (k) { r.lines.unshift(L(k.status === 'unexplained' ? 'unknown' : 'fact', `The deep study says: ${cut(k.answer, 420)}`)); if (r.kind === 'unknown') { r.kind = 'studied'; r.title = `Already studied: ${k.status}.`; r.lines = r.lines.slice(0, 1); r.source = 'The Unknown page'; } }
  return r;
}
function answer0(text, ctx) {
  const T = ctx.T, D = ctx.data || {}, P = ctx.spec ? { kind: 'exp', spec: ctx.spec } : parse(text, T), S = src(T), lines = [], follow = [];
  const done = (title, more) => ({ kind: P.kind, title, lines, follow, source: S, ...more });
  const nothing = (what) => L('unknown', `${what} has nothing published yet.`), mine = (ctx.mem || []);
  switch (P.kind) {
    case 'exp': return expReply(ctx, P.spec);
    case 'help': lines.push(L('fact', 'I turn a plain question about NQ into a test on every recorded session, and I say what is fact, estimate, idea or unknown.')); EXAMPLES.slice(0, 5).forEach((x) => follow.push({ q: x })); return done('Ask me anything about how NQ behaves.');
    case 'trade': { const m = similar(T); lines.push(L('fact', 'ATLAS Research is for study only. It never places, sizes or suggests a trade.')); if (m && m.near) { const i = T.cols.indexOf('up'), a = m.near.filter((k) => k.r[i] != null); lines.push(L('estimate', `The ${a.length} past sessions closest to ${m.date} closed above the open ${a.filter((k) => k.r[i]).length} times. That is a small group and proves nothing.`)); } follow.push({ q: 'Find historical sessions that resemble today' }); return done('I do not give trade calls.'); }
    case 'price': lines.push(L('unknown', 'This public page has no live NQ price, on purpose (exchange rules).'), L('fact', `The newest session in the table is ${T.last}.`)); return done('No live price here.', { needs: 'the private PC link' });
    case 'needs': { const [, name, need, known, where] = P.need; if (known) lines.push(L('fact', known)); lines.push(L('unknown', `To test it here, this needs ${need}`)); if (where) S0(lines, where); follow.push({ q: `Test when data arrives: ${cut(text, 120)}`, needs: need }); return done(known ? `${name}: tested before, no advantage proven.` : `${name}: this needs data I do not have.`, { needs: need, source: where || S }); }
    case 'day': { const r = T.rows.find((k) => k[0] === P.date); if (!r) { lines.push(L('unknown', `${P.date} is not in the table: a weekend, a holiday, or outside ${T.rows[0][0]} to ${T.last}.`)); return done('No session on that date.'); }
      for (const f of ['ret_pts', 'rth_rng_pts', 'gap_atr', 'on_rng_atr', 'vix_prev', 'hi_min', 'lo_min']) { const i = T.cols.indexOf(f); if (i > 0 && r[i] != null) lines.push(L('fact', `${lab(T, f)}: ${fmt(T, { f, stat: 'mean' }, r[i])}.`)); }
      for (const f of ['trend_day', 'reversal_day', 'gap_filled', 'ev_cpi', 'ev_nfp', 'ev_fomc']) { const i = T.cols.indexOf(f); if (i > 0 && r[i] === 1) lines.push(L('fact', `${lab(T, f)}.`)); }
      follow.push({ q: `Find sessions similar to ${P.date}` }); return done(`NQ on ${P.date}`, { dates: [P.date] }); }
    case 'similar': { const m = similar(T, P.date); if (!m || !m.near) { lines.push(L('unknown', m ? `Only ${m.few} sessions came before that date.` : 'That date is not in the table.')); return done('No comparison possible.'); }
      const g = (f) => T.cols.indexOf(f), a = m.near.filter((k) => k.r[g('ret_atr')] != null), ups = a.filter((k) => k.r[g('up')] === 1).length, sorted = a.map((k) => k.r[g('ret_atr')]).sort((x, y) => x - y), rg = a.map((k) => k.r[g('rth_rng_atr')]).sort((x, y) => x - y), base = run(T, { outcome: O('up', 'prob', '==', 1), where: [], to: m.date }, { draws: 200 });
      lines.push(L('fact', `The ${a.length} closest sessions before ${m.date}, on ${m.used.length} things known at the open. ${ups} closed above their open (${Math.round(ups / a.length * 100)}%, all days ${Math.round(base.val * 100)}%).`), L('estimate', `Their middle range was ${fmt(T, O('rth_rng_atr', 'mean'), rg[rg.length >> 1])}. Open to close, the middle half ended between ${fmt(T, O('ret_atr', 'mean'), sorted[Math.floor(a.length * 0.25)], true)} and ${fmt(T, O('ret_atr', 'mean'), sorted[Math.floor(a.length * 0.75)], true)}.`), L('unknown', 'Days that look alike at the open often end differently. This is context, not a forecast.'));
      follow.push({ q: 'How often does a big opening gap lead to a trend day?' }); return done(`Sessions most like ${m.date}${P.date ? '' : ' (the newest on file)'}`, { dates: a.slice(0, 8).map((k) => k.r[0]), table: { head: ['Session', 'Distance', 'Open to close', 'Range'], rows: a.slice(0, 8).map((k) => [k.r[0], k.d.toFixed(2), fmt(T, O('ret_atr', 'mean'), k.r[g('ret_atr')], true), fmt(T, O('rth_rng_atr', 'mean'), k.r[g('rth_rng_atr')])]) } }); }
    case 'scan': case 'momfail': case 'predictable': case 'avoid': {
      const o = P.kind === 'scan' ? P.outcome : P.kind === 'momfail' ? O('mom30_atr', 'mean') : P.kind === 'predictable' ? O('mom30_atr', 'prob', '>', 0) : O('rth_eff', 'mean'), R = scan(T, o), win = R.items.filter((a) => a.holm), b = R.items[0];
      if (P.kind === 'momfail') { const f = R.items.filter((a) => a.r.val < 0); lines.push(L('idea', 'Read as: when does the first half hour turn instead of carrying on? There, a trade against it would gain.')); if (f.length) R.items = f.concat(R.items.filter((a) => a.r.val >= 0)); }
      if (P.kind === 'predictable') lines.push(L('idea', 'Read as: when does the first half hour tell you the rest of the day?'));
      if (P.kind === 'avoid') lines.push(L('idea', 'Read as: which mornings lead to choppy days (much range, little progress)?'));
      lines.push(L('fact', `Searched ${R.tries} conditions known before ${R.before === '00:00' ? 'the session' : R.before + ' ET'}, on sessions up to ${TEST_TO}.`));
      lines.push(win.length ? L('fact', `${win.length} of them pass${win.length === 1 ? 'es' : ''} the strict bar for ${R.tries} tries: ${win.slice(0, 3).map((a) => `${sayCond(T, a.spec.where[0])} (${fmt(T, o, a.r.val)} against ${fmt(T, o, a.r.base.val)})`).join('; ')}.`) : L('fact', `None passes the strict bar for ${R.tries} tries. The best ones below can be luck.`));
      if (o.f === 'abs_ret_pts') lines.push(L('unknown', 'NQ is far higher now than in 2022, so any fixed number of points is easier to reach today. Conditions that were common lately get a head start.'));
      if (win[0]) { const h = run(T, { ...win[0].spec, from: HOLD_FROM, to: undefined }, { draws: 400 }); if (h.n >= 5) lines.push(L('fact', `Kept-back check of the first one, July 2026 on: ${fmt(T, o, h.val)} against ${fmt(T, o, h.base.val)} in ${h.n} sessions.`)); }
      const x = (win[0] || b); if (x) followUps(T, x.spec, x.r, ctx.hashes).slice(0, 3).forEach((k) => follow.push(k));
      return done(win.length ? `${sayCond(T, win[0].spec.where[0]).replace(/^./, (c) => c.toUpperCase())} stands out most.` : 'Nothing stands out for sure.', { table: scanTable(T, R), chart: x ? 'years' : undefined, spec: x && x.spec, result: x && x.r, tries: R.tries }); }
    case 'overnight': case 'week': {
      const lim = Date.now() - (P.kind === 'week' ? 7 : 1) * 864e5, j = arr(D.journal, 'items', 'entries').slice().sort((a, b) => (when(a) < when(b) ? 1 : -1)), m = mine.filter((e) => e.at > lim), good = m.filter((e) => e.result.verdict === 'holds up').sort((a, b) => pOf(a) - pOf(b));
      const ex = arr(D.experiments, 'items').filter((e) => /holds up|promising|supported/i.test(verdictOf(e))).sort((a, b) => pOf(a) - pOf(b));
      j.slice(0, P.kind === 'week' ? 4 : 3).forEach((x) => lines.push(L('fact', `${when(x).slice(0, 16)}: ${cut(x.title ? x.title + '. ' + (x.text || '') : txt(x), 220)}`)));
      if (P.kind === 'week' && ex[0]) lines.push(L('fact', `The research engine's strongest test: ${cut(ex[0].q || ex[0].title || ex[0].name, 200)}.`));
      lines.push(L('fact', m.length ? `On this phone: ${m.length.toLocaleString('en-US')} tests in the last ${P.kind === 'week' ? '7 days' : '24 hours'}, ${good.length} held up${good[0] ? `. Best: ${cut(sayQ(T, good[0].spec), 180)}` : ''}.` : `No tests ran on this phone in the last ${P.kind === 'week' ? '7 days' : '24 hours'}. It only works while the page is open.`));
      if (!j.length) lines.push(nothing('The research journal'));
      if (good[0]) { followUps(T, good[0].spec, good[0].result, ctx.hashes).slice(0, 2).forEach((k) => follow.push(k)); lines.push(L('unknown', `With ${m.length.toLocaleString('en-US')} tests, about ${Math.max(1, Math.round(m.length / 100))} can hold up by luck alone.`)); }
      return done(P.kind === 'week' ? 'The week\'s most interesting result' : 'Newest findings', good[0] ? { spec: good[0].spec, result: good[0].result, chart: good[0].spec.by ? 'groups' : 'years' } : {}); }
    case 'strongest': { const a = strongest(ctx), m = best(ctx), none = standing(D) === 0 || (a[0] && !/supported|forward/i.test(a[0].status)); if (funnel(D)) lines.push(L('fact', `The whole search so far: ${funnel(D)}.`)); if (a.length) { const s = a[0]; lines.push(L('fact', strat(s))); if (a.length > 1) lines.push(L('fact', `${a.length - 1} more on this page carry the same status: ${a.slice(1, 4).map((k) => k.name || k.id).join(', ')}.`)); } else lines.push(arr(D.strategies, 'items').length ? L('fact', `None of the ${arr(D.strategies, 'items').length} strategies on file has earned a supported status.`) : nothing('The strategy library'));
      if (m[0]) lines.push(L('fact', `Strongest tendency found on this phone: ${cut(sayQ(T, m[0].spec), 200)} (${fmt(T, m[0].spec.outcome, m[0].result.val)} against ${fmt(T, m[0].spec.outcome, m[0].result.base.val)}). A tendency is not a strategy.`));
      follow.push({ q: 'Try to disprove our strongest finding' }); return done(a.length && !none ? `${a[0].name || a[0].id} has the best status: ${a[0].status}` : `No strategy has strong evidence yet.${a.length ? ` The best status is "${a[0].status}".` : ''}`, m[0] ? { spec: m[0].spec, result: m[0].result, chart: 'years' } : {}); }
    case 'losing': { const it = arr(D.strategies, 'items'), a = it.filter((s) => /degrad/i.test(s.status)), y = String(T.last).slice(0, 4), val = (v) => (typeof v === 'number' ? v : v && typeof v === 'object' ? (v.net != null ? v.net : v.val != null ? v.val : v.pf != null ? v.pf - 1 : null) : null);
      const drop = it.filter((s) => { let b = s.by && s.by.year; if (!b) return false; if (Array.isArray(b)) b = Object.fromEntries(b.map((k) => [k.y, k.net != null ? k.net : k.netR])); const now = val(b[y]), old = Object.keys(b).filter((k) => k < y).map((k) => val(b[k])).filter((v) => v != null); return now != null && now < 0 && old.length && old.filter((v) => v > 0).length > old.length / 2; });
      if (a.length) a.slice(0, 4).forEach((s) => lines.push(L('fact', strat(s)))); if (drop.length) lines.push(L('fact', `Mostly positive before, negative in ${y}: ${[...new Set(drop.map((s) => s.name || s.id))].slice(0, 5).join(', ')}. None of them ever earned a supported status, so this is a fading backtest, not a fading edge.`)); if (!it.length) lines.push(nothing('The strategy library')); else if (!a.length && !drop.length) lines.push(L('fact', `None of the ${it.length} strategies on file is marked as degrading, and none was mostly positive before and negative in ${y}.`));
      const dr = arr(D.unknown, 'drift').filter((x) => x.odd); if (dr.length) lines.push(L('fact', `Unlike the past, last 40 sessions: ${dr.map((x) => `${x.name} ${x.now}, usually ${x.usual}`).join('; ')}.`)); const m = best(ctx).map((e) => ({ e, h: run(T, { ...e.spec, from: HOLD_FROM, to: undefined }, { draws: 200 }) })).filter((k) => k.h.n >= 10 && k.h.diff * k.e.result.diff < 0); if (m.length) lines.push(L('fact', `${m.length} tendencies found on this phone point the other way since July 2026. First: ${cut(sayQ(T, m[0].e.spec), 180)}.`));
      return done(a.length + drop.length ? `${a.length + drop.length} on file look weaker in ${y}.` : 'No clear case of a fading edge on file.'); }
    case 'disprove': { const cand = (ctx.last && ctx.last.spec && (ctx.last.spec.where || []).length && /\b(this|it|that)\b/.test(clean(text))) ? ctx.last.spec : (best(ctx)[0] || {}).spec; let sp = cand; const sk = arr(D.skeptic, 'items', 'reviews', 'assessments'); if (sk[0]) lines.push(L('fact', `The Skeptic's newest review: ${sk[0].name || sk[0].title || 'no name'}, ${sk[0].status || 'no status'}. ${cut(sk[0].why || txt(sk[0]), 200)}${standing(D) === 0 ? ' No strategy stands once every try is counted.' : ''}`));
      if (!sp) { const R = scan(T, O('rth_rng_atr', 'mean')); sp = R.items[0] && R.items[0].spec; lines.push(L('idea', 'Nothing has held up on this phone yet, so I searched for the strongest range tendency first and attacked that.')); }
      const a = attack(T, sp); lines.push(L('fact', `Under attack: ${cut(sayQ(T, sp), 220)}.`)); a.hits.forEach((h) => lines.push(L(h.ok ? 'fact' : 'unknown', `${h.name}: ${h.ok ? 'survives' : 'FAILS'}. ${h.t}`)));
      followUps(T, sp, a.r, ctx.hashes).slice(0, 2).forEach((k) => follow.push(k)); return done(a.lost ? `It failed ${a.lost} of ${a.hits.length} attacks.` : `It survived all ${a.hits.length} attacks.`, { spec: sp, result: a.r, chart: 'years' }); }
    case 'unexplained': { const u0 = arr(D.unknown, 'items', 'anomalies'), u1 = u0.filter((x) => /unexplained/i.test(x.status)), u = u0.some((x) => x.status) ? u1 : u0; if (u0.length && !u.length) { if (D.unknown.headline) lines.push(L('fact', cut(D.unknown.headline, 420))); arr(D.unknown, 'questions').filter((x) => x.status === 'unexplained').slice(0, 3).forEach((x) => lines.push(L('unknown', `${x.q} ${cut(x.answer, 200)}`))); } u.slice(0, 4).forEach((x) => lines.push(L('unknown', cut((x.title ? x.title + '. ' : '') + txt(x), 240)))); if (!u0.length) { lines.push(nothing('The Unknown')); }
      const m = best(ctx)[0]; if (m) { lines.push(L('unknown', `From this phone: ${cut(sayQ(T, m.spec), 200)}. It held up in the test, and I have no proven reason for it.`)); followUps(T, m.spec, m.result, ctx.hashes).slice(0, 3).forEach((k) => follow.push(k)); }
      return done(u.length ? `${u.length} things on the board have no explanation yet.` : 'What I cannot explain yet'); }
    case 'overlook': { const n = {}; T.cols.slice(1).forEach((f) => { if ((T.feats[f] || {}).role === 'context') n[f] = 0; }); mine.forEach((e) => (e.spec.where || []).map((c) => c.f).concat(e.spec.by || []).forEach((f) => { if (n[f] !== undefined) n[f]++; })); const js = JSON.stringify(D.experiments || ''); Object.keys(n).forEach((f) => { n[f] += js.split(`"${f}"`).length - 1; }); const a = Object.keys(n).sort((x, y) => n[x] - n[y]).slice(0, 5);
      lines.push(L('fact', `Least studied so far: ${a.map((f) => `${lab(T, f)} (${n[f]} tests)`).join(', ')}.`), L('unknown', 'Not in the table at all: order flow, interest rates, tech stocks and earnings, breadth, volume at price.')); a.slice(0, 4).forEach((f) => { const s = { id: null, where: [], outcome: DIR[Object.keys(DIR).sort().find((h) => h >= knownAt(T, f)) || '12:00'], by: f }; s.q = sayQ(T, s); follow.push({ q: s.q, spec: s }); }); return done('The blind spots'); }
    case 'novel': { const s = novel(T, ctx.hashes, ctx.seed || Date.now()); if (!s) return done('Every pair I tried was tested before.'); const r = expReply(ctx, s); r.kind = 'novel'; r.lines.unshift(L('idea', `New to this phone's memory: ${sayQ(T, s)}.`)); return r; }
    case 'regime': { const g = arr(D.regimes, 'items', 'regimes', 'states'), c = D.regimes && (D.regimes.now || D.regimes.current || D.regimes.today); if (c) lines.push(L('estimate', `Now: ${cut(typeof c === 'object' ? c.line || c.name || c.label || txt(c) : c, 260).replace(/\.$/, '')}.`)); g.slice(0, 6).forEach((x) => lines.push(L('fact', cut(`${x.name || x.label || x.id}: ${x.n ? x.n + ' sessions. ' : ''}${x.text || x.line || x.why || ''}`, 200)))); if (!g.length) { lines.push(nothing('The regime page')); const s = { id: null, q: text, where: [], outcome: O('rth_rng_atr', 'mean'), by: 'vix_prev' }, r = expReply(ctx, s); lines.push(L('idea', 'Meanwhile, a simple split by the VIX.')); r.lines = lines.concat(r.lines); r.kind = 'regime'; return r; } return done('Market environments on file'); }
    case 'queue': { const a = arr(D.queue, 'items', 'queue'), m = ctx.queue || []; if (a.length) lines.push(L('fact', `Engine queue, ${((D.queue && D.queue.total) || a.length).toLocaleString('en-US')} waiting. Next: ${a.slice(0, 3).map((x) => cut(x.q || txt(x), 150)).join('; ')}.`)); else lines.push(nothing('The engine queue')); lines.push(L('fact', `This phone: ${m.length} waiting.${m[0] ? ' Next: ' + cut(m[0].q, 140) + '.' : ''}`)); return done('What is being investigated'); }
    case 'rejected': { const it = arr(D.strategies, 'items').filter((s) => /reject/i.test(s.status)), m = mine.filter((e) => e.result.verdict === 'no edge'); const nr = (D.strategies && D.strategies.statuses && D.strategies.statuses.Rejected) || it.length; if (nr) lines.push(L('fact', `The engine rejected ${nr.toLocaleString('en-US')} strategies of its own.`)); if (it.length) { it.slice(0, 3).forEach((s) => lines.push(L('fact', strat(s)))); }
      const con = arr(D.unknown, 'concepts'); if (con.length) { const bad = con.filter((x) => /no edge|no measurable/i.test(x.verdict)); lines.push(L('fact', `${bad.length} of ${con.length} classic ideas show no measurable edge in their plainest form, costs in: ${bad.slice(0, 6).map((x) => x.name).join(', ')} and more.`)); } lines.push(L('fact', 'Tested here with costs and rejected: Silver Bullet, the ICT 2022 model, the Judas swing, VWAP band fades, the 80% value-area rule. 66 textbook ideas were rejected in one hunt on 2026-12-07.')); if (m.length) lines.push(L('fact', `On this phone, ${m.length.toLocaleString('en-US')} tests found no difference.`)); return done('Popular ideas with no measurable advantage here', { source: 'docs/TESTED_AND_REJECTED.md' }); }
    case 'count': { const s = D.status || {}, e = D.experiments || {}; if (typeof e.total === 'number') lines.push(L('fact', `Research engine: ${e.total.toLocaleString('en-US')} experiments.`)); else if (!e.items) lines.push(nothing('The engine\'s experiment count')); const n = (D.strategies && D.strategies.total) || arr(D.strategies, 'items').length; if (n) lines.push(L('fact', `Strategies tried by the engine: ${n.toLocaleString('en-US')}.`)); lines.push(L('fact', `This phone: ${mine.length.toLocaleString('en-US')} tests kept.`), L('fact', S)); return done(`${T.rows.length.toLocaleString('en-US')} sessions, ${(T.cols.length - 1)} facts each`); }
    case 'papers': { const a = arr(D.inbox, 'items'); a.slice(0, 4).forEach((x) => lines.push(L('idea', `${cut(x.title, 140)} (${x.published || x.date || 'no date'}). Test: ${cut(txt(x.idea) || txt(x.hypothesis), 160)}`))); if (!a.length) lines.push(nothing('The research inbox')); a.filter((x) => x.idea && x.idea.spec).slice(0, 3).forEach((x) => follow.push({ q: x.idea.text, spec: x.idea.spec })); return done(`${a.length} papers in the inbox`, { source: 'arXiv, OpenAlex and Federal Reserve pages. Each paper is linked in the inbox.' }); }
    case 'briefing': { const b = D.briefing; const pl = b && (b.lines || b.items || b.sections || b.points); if (b && b.at) lines.push(L('fact', `Written ${b.at}.`)); if (b && b.headline) lines.push(L('estimate', cut(b.headline, 300))); if (b && typeof b.text === 'string') lines.push(L('fact', cut(b.text, 500))); arr(pl).slice(0, 9).forEach((x) => lines.push(L(/estimate/.test(x.kind) ? 'estimate' : /unknown/.test(x.kind) ? 'unknown' : /idea|hypoth/.test(x.kind) ? 'idea' : 'fact', cut((x.title || x.label ? (x.title || x.label) + ': ' : '') + txt(x), 220)))); if (!lines.length) lines.push(nothing('The briefing')); follow.push({ q: 'Find historical sessions that resemble today' }); return done('The briefing'); }
    default: lines.push(L('unknown', 'I could not turn that into a test. Name something that is known (a gap, a weekday, the VIX, a news day) and what you want to know (range, direction, a chance).')); EXAMPLES.slice(0, 4).forEach((x) => follow.push({ q: x })); return done('I did not understand that one.');
  }
}
function S0(lines, where) { lines.push(L('idea', `The full record: ${where}.`)); }

/** a spec from outside (an AI, a saved link): only known columns, operators and sizes get through; null = refused */
export function vet(T, s) {
  if (!s || typeof s !== 'object' || !s.outcome) return null;
  const ok = (f) => typeof f === 'string' && f !== 'date' && (T.cols.indexOf(f) >= 0 || ['_year', '_month', '_dow'].indexOf(f) >= 0), val = (v) => ['number', 'boolean'].indexOf(typeof v) >= 0 || (typeof v === 'string' && v.length < 40), W = Array.isArray(s.where) ? s.where : [];
  if (W.length > 4 || !W.every((c) => c && ok(c.f) && (c.op === 'in' ? Array.isArray(c.v) && c.v.length && c.v.length < 13 && c.v.every(val) : ['>', '<', '>=', '<=', '=='].indexOf(c.op) >= 0 && val(c.v)))) return null;
  const o = s.outcome; if (!ok(o.f) || ['mean', 'median', 'prob'].indexOf(o.stat) < 0 || (o.stat === 'prob' && (['>', '<', '>=', '<=', '=='].indexOf(o.op) < 0 || !val(o.v)))) return null;
  const out = { id: null, q: String(s.q || '').slice(0, 200), where: W.map((c) => ({ f: c.f, op: c.op, v: c.v })), outcome: o.stat === 'prob' ? O(o.f, 'prob', o.op, o.v) : O(o.f, o.stat) };
  if (s.by) { if (!ok(s.by)) return null; out.by = s.by; }
  for (const k of ['from', 'to']) if (/^\d{4}-\d\d-\d\d$/.test(s[k] || '')) out[k] = s[k];
  return out;
}
