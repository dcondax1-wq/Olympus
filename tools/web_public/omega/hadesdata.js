// HADES data (night-omega-trade2 2026-12-08): reads omega/data/nemesis.json (research/atomic/nemesis.py; write-up research/atomic/ROUND2.md)
// and turns it into plain rows and plain sentences. Pure functions, no DOM: every $ and every share below is the file's own number;
// the sentences only compare those numbers (no new figure is made up). Backtest research, never money.

export const PERIODS = [
  { k: '2026H1', name: '2026 Jan-Jun', short: 'Jan-Jun', note: 'LIT was picked on this half' },
  { k: '2026H2', name: '2026 Jul-Dec', short: 'Jul-Dec', note: 'the check half' },
  { k: '2021-25', name: '2021-25', short: '2021-25', note: 'the reference years' },
];
// the backtest size is not in nemesis.json: research/atomic/ROUND2.md states it (a 'size' field in the file wins when it appears)
export const SIZE_NOTE = {
  LIT: "LIT's standard backtest size ($800 risk a trade up to a 20-pt stop), not your eval size",
  ATLAS: 'a fixed $250 a trade (the book tools/edge_health.py reads)',
};
export const BOT_INFO = {
  LIT: { title: 'LIT', who: "Zlarior's strategy (liquidity sweeps)" },
  ATLAS: { title: 'ATLAS', who: 'ATLAS: EMA · MACD · S/R members' },
};

const num = (x) => (typeof x === 'number' && Number.isFinite(x) ? x : null);
const isObj = (x) => x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);

export const usd = (v) => {
  const x = num(v); if (x == null) return '—';
  const a = Math.round(Math.abs(x)).toLocaleString('en-US');
  return (x < 0 ? '−$' : '$') + a;
};
export const usdK = (v) => {
  const x = num(v); if (x == null) return '—';
  const a = Math.abs(x), s = a >= 10000 ? (a / 1000).toFixed(0) + 'k' : a >= 1000 ? (a / 1000).toFixed(1) + 'k' : String(Math.round(a));
  return (x < 0 ? '−$' : '$') + s;
};
export const pct = (v) => (num(v) == null ? '—' : String(Math.round(v * 1000) / 10) + '%');

/** a scenario name in plain words */
export function label(name) {
  const n = String(name || '');
  let m;
  if (n === 'base') return 'Base (costs in)';
  if (n === 'replica base') return 'Base, replica (for the late tests)';
  if ((m = /^slip\+(\d+)$/.exec(n))) return `+${m[1]} tick${m[1] === '1' ? '' : 's'} a side`;
  if ((m = /^delay(\d+)( \(replica\))?$/.exec(n))) return `${m[1]} bar${m[1] === '1' ? '' : 's'} late${m[2] ? ' (replica)' : ''}`;
  if ((m = /^comm x([\d.]+)$/.exec(n))) return `Commission x${m[1]}`;
  if ((m = /^miss(\d+)$/.exec(n))) return `${m[1]}% of fills missed`;
  if ((m = /^stack: (.+)$/.exec(n))) return 'All together: ' + m[1].split(/,\s*/).map((p) => label(p.trim()).replace(/ a side$/, '').replace(/ of fills missed$/, ' missed').replace(/^Commission/, 'commission')).join(', ');
  return n;
}

/** the scenarios of one bot as display rows: single runs, and 5/50/95 bands for the random missed-fill runs */
export function rows(bot) {
  const out = [], byKey = {};
  for (const s of arr(bot && bot.scenarios)) {
    if (!isObj(s) || !s.name || !s.period) continue;
    const m = /^(.*?) p(5|50|95)$/.exec(String(s.name));
    const key = m ? m[1] : String(s.name), band = !!m;
    let r = byKey[key];
    if (!r) { r = byKey[key] = { key, label: label(key), kind: band ? 'band' : 'one', v: {} }; out.push(r); }
    const cell = { net: num(s.net_usd), pf: num(s.pf), dd: num(s.max_dd_usd), pm: num(s.per_month_usd), tw: num(s.trades_wk), n: num(s.n) };
    if (band) { r.v[s.period] = r.v[s.period] || {}; r.v[s.period]['p' + m[2]] = cell; } else r.v[s.period] = cell;
  }
  // the neighbourhood (random joint changes of the settings) as one more band row, with the live setting's own result
  const c = isObj(bot && bot.cloud) ? bot.cloud : null;
  if (c) {
    const r = { key: 'cloud', label: `Neighbour settings (${cloudN(bot) || 'random'} random changes)`, kind: 'cloud', v: {} };
    for (const p of PERIODS) {
      const x = c[p.k];
      if (isObj(x)) r.v[p.k] = { p5: { net: num(x.p5) }, p50: { net: num(x.p50) }, p95: { net: num(x.p95) }, live: num(x.live), share: num(x.share_profitable), livePct: num(x.live_pct) };
    }
    out.push(r);
  }
  return out;
}
/** the value a row is judged by in one period: the run's net, or the band's median */
export const mid = (r, p) => { const x = r && r.v[p]; if (!x) return null; return r.kind === 'one' ? x.net : x.p50 ? x.p50.net : null; };
/** the base the row compares with (late-entry replica runs compare with the replica base) */
export function baseOf(rs, r) {
  const rep = /replica/.test(r.key) && rs.find((x) => x.key === 'replica base');
  return rep || rs.find((x) => x.key === 'base') || null;
}
/** a cell's tone: 'base' | 'ok' (>= 75% of base) | 'cut' (0..75%) | 'neg' (below zero) */
export function tone(rs, r, p) {
  const v = mid(r, p), b = mid(baseOf(rs, r), p);
  if (v == null) return 'none';
  if (r.key === 'base' || r.key === 'replica base') return v < 0 ? 'neg base' : 'base';
  if (v < 0) return 'neg';
  if (b == null || b <= 0) return 'ok';
  return v >= 0.75 * b ? 'ok' : 'cut';
}

export function cloudN(bot) {
  const m = /(\d+) random joint changes/.exec(String((bot && bot.plateau) || ''));
  return m ? +m[1] : null;
}
const first = (t) => { const s = String(t || '').trim(); const m = /^(.+?[.!?])(\s|$)/.exec(s); return m ? m[1] : s; };
export const firstSentence = first;

function find(rs, key) { return rs.find((r) => r.key === key) || null; }
function word(r) {
  if (r >= 0.4 && r <= 0.6) return 'about half of the backtest';
  if (r >= 0.85) return `close to the backtest (about ${Math.round(r * 10) * 10}%)`;
  return `about ${Math.round(r * 10) * 10}% of the backtest`;
}

/** the plain facts of one bot, each built only from the file's numbers. -> { head, lines: [..] } */
export function facts(bot) {
  const rs = rows(bot), name = String((bot && bot.bot) || '?'), lines = [], head = [];
  const H = ['2026H1', '2026H2'];
  // 1. worse fills and missed trades
  const s2 = find(rs, 'slip+2'), m20 = find(rs, 'miss20');
  const has = (r) => r && H.every((p) => mid(r, p) != null);
  const tested = [s2, m20].filter(has);
  if (tested.length) {
    const fine = tested.every((r) => H.every((p) => mid(r, p) > 0));
    const still = fine ? 'still ' : '';
    const bits = [];
    if (has(s2)) bits.push(`+2 ticks a side ${still}${usd(mid(s2, '2026H1'))} / ${usd(mid(s2, '2026H2'))} in 2026 Jan-Jun / Jul-Dec`);
    if (has(m20)) bits.push(`1 fill in 5 missed ${still}${usd(mid(m20, '2026H1'))} / ${usd(mid(m20, '2026H2'))} (median of the random runs)`);
    lines.push(`Worse fills: ${bits.join('; ')}.`);
    if (fine) head.push(has(s2) && has(m20) ? 'fine with worse fills and missed trades' : has(s2) ? 'fine with worse fills' : 'fine with missed trades');
    else head.push(`${has(s2) && has(m20) ? 'worse fills or missed trades' : has(s2) ? 'worse fills' : 'missed trades'} turn a 2026 half negative`);
  }
  // 2. entering late (the replica runs compare with the replica base)
  const late = find(rs, 'delay2') || find(rs, 'delay2 (replica)');
  if (late) {
    const b = baseOf(rs, late), parts = [];
    let cut = null, mixed = false;
    for (const p of H) {
      const v = mid(late, p), bv = mid(b, p); if (v == null || bv == null) continue;
      parts.push(`${p === '2026H1' ? 'Jan-Jun' : 'Jul-Dec'} ${usd(v)} (base ${usd(bv)})`);
      if (v > bv) mixed = true;
      if (bv > 0 && v < 0.6 * bv && (!cut || v / bv < cut.r)) cut = { p, v, bv, r: v / bv };
    }
    if (parts.length) lines.push(`Entering 2 bars late${/replica/.test(late.key) ? ' (replica)' : ''}: ${parts.join(', ')}.`);
    if (cut && !mixed) head.push(`entering 2 bars late cuts ${cut.p === '2026H1' ? 'Jan-Jun' : 'Jul-Dec'} from ${usd(cut.bv)} to ${usd(cut.v)}`);
    else if (cut && mixed) lines.push('Late entries are mixed: one 2026 half drops, the other rises.');
  }
  // 3. the neighbourhood of settings
  const c = isObj(bot && bot.cloud) ? bot.cloud : {}, n = cloudN(bot), exits = /varies the exits/.test(String(bot && bot.plateau));
  const sh = (p) => num(isObj(c[p]) ? c[p].share_profitable : null);
  if (sh('2026H1') != null && sh('2026H2') != null) {
    const what = `${n || 'the'} random ${exits ? 'exit' : 'setting'} tweaks`;
    if (sh('2026H1') === 1 && sh('2026H2') === 1) {
      head.push(`every one of ${what} made money in both 2026 halves`);
      lines.push(`Every one of ${what} made money in both 2026 halves${sh('2021-25') != null ? ` (${pct(sh('2021-25'))} in 2021-25)` : ''}.`);
    } else lines.push(`Of ${what}, ${pct(sh('2026H1'))} made money in Jan-Jun, ${pct(sh('2026H2'))} in Jul-Dec${sh('2021-25') != null ? ` and ${pct(sh('2021-25'))} in 2021-25` : ''}.`);
  }
  // 4. what to expect live: the typical neighbour vs the live setting in the check half
  const x2 = isObj(c['2026H2']) ? c['2026H2'] : null;
  if (x2 && num(x2.p50) != null && num(x2.live) > 0) {
    const r = x2.p50 / x2.live;
    lines.push(`The typical neighbouring setting made ${usd(x2.p50)} in Jul-Dec against the live setting's ${usd(x2.live)} (live beats ${num(x2.live_pct) != null ? Math.round(x2.live_pct * 10) / 10 + '%' : 'most'} of them): expect ${word(r)} live.`);
    if (r < 0.75) head.push(r >= 0.4 && r <= 0.6 ? 'expect about half the backtest live' : `expect about ${Math.round(r * 10) * 10}% of the backtest live`);
  }
  // 5. the reference years
  const b = find(rs, 'base');
  const b0 = b && b.v['2021-25'];
  if (b0 && b0.net != null) {
    const s2r = s2 && s2.v['2021-25'];
    const flat = b0.pf != null && b0.pf < 1.02;
    lines.push(`2021-25 (reference): ${usd(b0.net)} at base (PF ${b0.pf != null ? b0.pf.toFixed(2) : '—'})${s2r && s2r.net != null ? `, ${usd(s2r.net)} at +2 ticks` : ''}${flat ? ': flat before 2026' : s2r && s2r.pf != null && s2r.pf < 1.02 ? ': thin before 2026, costs decide it' : ''}.`);
  }
  return { name, head: head.length ? `${name}: ${head.join('; ')}.` : `${name}: ${first(bot && bot.verdict) || 'no summary in the file'}`, lines };
}

/** PBO / deflated Sharpe with one plain meaning each */
export function overfit(bot) {
  const o = isObj(bot && bot.overfit) ? bot.overfit : {}, nVar = arr(bot && bot.neighbourhood).length;
  const pbo = (v) => (v == null ? 'not in the file' : v < 0.5 ? 'more likely skill than luck' : 'more likely luck than skill');
  const dsr = (v) => (v == null ? 'not in the file' : v >= 0.9 ? 'strong: likely a real edge' : v >= 0.5 ? 'fair' : 'weak: could be luck');
  return {
    pbo: [
      { k: '2026', v: num(o.pbo_2026), say: pbo(num(o.pbo_2026)) },
      { k: '2021-26', v: num(o.pbo_all), say: pbo(num(o.pbo_all)) },
    ],
    dsr: [
      { k: `2026, ${nVar || 'its'} settings tested`, v: num(o.dsr_2026), say: dsr(num(o.dsr_2026)) },
      { k: '2026, if ~1,000 were ever tried', v: num(o.dsr_2026_n1000), say: dsr(num(o.dsr_2026_n1000)) },
      { k: '2021-26', v: num(o.dsr_all), say: dsr(num(o.dsr_all)) },
    ],
  };
}

const CONTRAST = { 'hmm s1 vs rest': 'Market state 1 (2-state HMM) vs the rest', 'trend strong vs weak': 'Strong vs weak trend days', 'vol hi vs lo': 'High vs low volatility days' };
/** MORPHEUS: the regime contrasts, in words */
export function regimes(d) {
  const R = arr(d && d.regimes).filter(isObj);
  const val = R.filter((r) => String(r.verdict).toUpperCase() === 'VALIDATED').length;
  const fit = isObj(d && d.regime_fit) ? d.regime_fit : {};
  const range = (o) => { const v = Object.values(isObj(o) ? o : {}).map(num).filter((x) => x != null); return v.length ? [Math.min(...v), Math.max(...v)] : null; };
  return {
    n: R.length, validated: val,
    head: R.length ? `${val} of ${R.length} regime rules validated${val === 0 ? ": don't gate either bot on a regime" : ''}.` : null,
    stay: { vol: range(fit.vol_tercile_stay), hmm: range(fit.stay), states: num(fit.hmm_states) },
    rows: R.map((r) => ({ bot: String(r.bot || ''), what: CONTRAST[r.contrast] || String(r.contrast || ''), verdict: String(r.verdict || ''),
      v: PERIODS.map((p) => { const x = isObj(r[p.k]) ? r[p.k] : null; return { p, d: x ? num(x.usd_per_trade) : null, nIn: x ? num(x.n_in) : null, nOut: x ? num(x.n_out) : null, q: x ? num(x.q_all) : null }; }) })),
  };
}

const FEATURE = { pre0930: 'before 09:30 ET' };
/** ORACLE: "will it hit the target before the stop?" Usable only if it beats the plain base rate on the check half */
export function oracle(d) {
  const o = isObj(d && d.oracle) ? d.oracle : null;
  if (!o) return null;
  const per = PERIODS.map((p) => {
    const x = isObj(o[p.k]) ? o[p.k] : null;
    if (!x) return { p, n: null };
    const bm = num(x.brier_model), bb = num(x.brier_base);
    return { p, n: num(x.n), skill: bm != null && bb ? 1 - bm / bb : null, llm: num(x.logloss_model), llb: num(x.logloss_base) };
  });
  const chk = per.find((x) => x.p.k === '2026H2');
  const usable = !!(chk && chk.skill != null && chk.skill > 0 && chk.llm != null && chk.llb != null && chk.llm < chk.llb && String(o.verdict).toUpperCase() === 'VALIDATED');
  return { usable, verdict: String(o.verdict || ''), base: num(o.base_rate), features: arr(o.features).map((f) => FEATURE[f] || String(f)), per,
    head: usable ? 'A usable forecast (it beat the base rate on the check half).' : 'No usable forecast: on the check half it did not beat simply assuming the base rate.' };
}
