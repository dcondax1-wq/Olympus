/* OBSIDIAN 2.0 money core (PROJECT ASCEND 2026-12-09). Pure functions (node tests import them) + this phone's own entries.
 *
 * Two kinds of numbers, never mixed up:
 *   from the repo   money/truth.json: payouts that reached the bank (realized), eval purchases (spent: confirmed + drafts waiting for
 *                   the owner's yes), open sim/eval profit (NOT money), projections (ESTIMATES). Built by tools/money/truth_build.py.
 *   entered by you  everything the repo cannot know (job income, Mercury revenue, personal spending, subscriptions, bills, savings,
 *                   goals, the Freedom plan). Saved in this browser only (localStorage 'ren.money.v1', every access in try/catch),
 *                   with export / import as a JSON file. Each entered row is labeled "entered by you" on the page.
 *
 * Rules: sim profit and ESTIMATES are never in a total, never in Freedom readiness. No number is made up: a missing input is null and the
 * page says what to enter. Classic-safe ES module, no DOM here. */

export const KEY = 'ren.money.v1';
export const KIND = 'olympus-money-entries';
export const SOURCES = { job: 'Job (employment)', mercury: 'Mercury agency', biz: 'Other business', other: 'Other income' };
export const BIZ_SOURCES = ['payout', 'mercury', 'biz'];
export const DEFAULT_TAX = 30;     // the same default as business/taxes.js, Oikos and the Ledger
export const MILESTONE = 10000;    // the owner's $10k / month milestone

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const pos = (v) => { const n = typeof v === 'string' ? Number(v.replace(/[$,\s]/g, '')) : v; return typeof n === 'number' && Number.isFinite(n) && n >= 0 ? Math.round(n * 100) / 100 : null; };
const str = (s, n) => String(s == null ? '' : s).replace(/[\u0000-\u001f]/g, ' ').trim().slice(0, n || 80);
const ymOk = (s) => /^20\d\d-(0[1-9]|1[0-2])(-\d\d)?$/.test(String(s || ''));

/** New York 'YYYY-MM-DD' of epoch seconds */
export function etDay(t) {
  try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date(t * 1000)); } catch (e) { return new Date(t * 1000).toISOString().slice(0, 10); }
}
export const ymOf = (d) => String(d || '').slice(0, 7);
/** the n months ending with ym (oldest first): ['2026-07', ..., '2026-12'] */
export function monthsBack(ym, n) {
  let [y, m] = ym.split('-').map(Number); const out = [];
  for (let k = 0; k < n; k++) { out.unshift(`${y}-${String(m).padStart(2, '0')}`); m -= 1; if (!m) { m = 12; y -= 1; } }
  return out;
}
export const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
export const monName = (ym) => MON[Number(ym.slice(5, 7)) - 1] || ym;

/* ------------------------------------------------------------------ the owner's entries */
export function blank() {
  return { kind: KIND, v: 1, income: [], spend: [], recur: [], goals: [],
    plan: { job: null, essentials: null, bizCosts: null, taxPct: DEFAULT_TAX, savings: null, emergency: null, milestone: MILESTONE } };
}
let seq = 0;
export const newId = () => `e${Date.now().toString(36)}${(seq++).toString(36)}`;
/** clean any object into the entries shape (import and load both go through here: bad rows are dropped, never guessed) */
export function clean(x) {
  const o = blank(); if (!isObj(x)) return o;
  const id = (r) => str(r.id, 24) || newId();
  o.income = arr(x.income).filter(isObj).map((r) => ({ id: id(r), date: ymOk(r.date) ? String(r.date) : '', src: SOURCES[r.src] ? r.src : 'other', label: str(r.label), usd: pos(r.usd) }))
    .filter((r) => r.date && r.usd != null).slice(-500);
  o.spend = arr(x.spend).filter(isObj).map((r) => ({ id: id(r), date: ymOk(r.date) ? String(r.date) : '', scope: r.scope === 'personal' ? 'personal' : 'business', label: str(r.label), usd: pos(r.usd), essential: !!r.essential }))
    .filter((r) => r.date && r.usd != null).slice(-500);
  o.recur = arr(x.recur).filter(isObj).map((r) => ({ id: id(r), label: str(r.label), usd: pos(r.usd), scope: r.scope === 'personal' ? 'personal' : 'business', kind: r.kind === 'bill' ? 'bill' : 'subscription',
    day: Math.max(1, Math.min(31, Math.round(Number(r.day) || 1))), start: ymOk(r.start) ? String(r.start).slice(0, 7) : '', end: ymOk(r.end) ? String(r.end).slice(0, 7) : '', essential: !!r.essential }))
    .filter((r) => r.label && r.usd != null && r.start).slice(-200);
  o.goals = arr(x.goals).filter(isObj).map((r) => ({ id: id(r), label: str(r.label), target: pos(r.target), saved: pos(r.saved) || 0 })).filter((r) => r.label && r.target).slice(-30);
  const p = isObj(x.plan) ? x.plan : {};
  o.plan = { job: pos(p.job), essentials: pos(p.essentials), bizCosts: pos(p.bizCosts), taxPct: pos(p.taxPct) != null && p.taxPct <= 70 ? pos(p.taxPct) : DEFAULT_TAX,
    savings: pos(p.savings), emergency: pos(p.emergency), milestone: pos(p.milestone) || MILESTONE };
  return o;
}
export function load(store) {
  try { const s = store || globalThis.localStorage; const raw = s && s.getItem(KEY); return raw ? clean(JSON.parse(raw)) : blank(); } catch (e) { return blank(); }
}
export function save(E, store) {
  try { const s = store || globalThis.localStorage; s.setItem(KEY, JSON.stringify(clean(E))); return true; } catch (e) { return false; }
}
export function exportText(E, nowS) { return JSON.stringify({ ...clean(E), exported: etDay(nowS || Date.now() / 1000) }, null, 1); }
/** -> { ok, E, n, error } ; refuses anything that is not this page's export */
export function importText(text) {
  try {
    const x = JSON.parse(String(text || ''));
    if (!isObj(x) || x.kind !== KIND) return { ok: false, error: 'This is not an Olympus money export.' };
    const E = clean(x); return { ok: true, E, n: E.income.length + E.spend.length + E.recur.length + E.goals.length };
  } catch (e) { return { ok: false, error: 'The file is not valid JSON.' }; }
}

/* ------------------------------------------------------------------ the repo's money truth, reshaped */
export function repo(truth) {
  const T = isObj(truth) ? truth : {}, ok = (b) => isObj(b) && b.state === 'ok';
  const R = ok(T.realized) ? T.realized : null, S = ok(T.spent) ? T.spent : null, O = ok(T.open) ? T.open : null;
  const conf = S ? arr(S.items).filter(isObj).filter((i) => num(i.usd) != null) : [];
  return {
    has: !!(R || S), built: num(T.built), asof: String(T.asof || ''),
    payouts: R ? arr(R.items).filter(isObj).map((i) => ({ date: String(i.date || i.received || i.asof || ''), usd: num(i.received_usd) ?? num(i.usd) ?? num(i.amount) })).filter((i) => ymOk(i.date) && i.usd != null) : [],
    paid: R ? num(R.total) : null,
    fees: conf.map((i) => ({ date: String(i.date || ''), usd: i.usd, what: String(i.what || ''), type: String(i.type || '') })).filter((i) => ymOk(i.date)),
    feesTotal: S ? num(S.confirmed_total) ?? num(S.total) : null,
    drafts: S ? arr(S.drafts).filter(isObj).map((i) => ({ date: String(i.date || ''), usd: num(i.usd), what: String(i.what || '') })).filter((i) => i.usd != null) : [],
    draftTotal: S ? num(S.draft_total) : null,
    questions: S ? arr(S.questions).filter(isObj).length : 0,
    sim: O ? { total: num(O.total), items: arr(O.items).filter(isObj).map((i) => ({ name: String(i.name || ''), stage: String(i.stage || ''), profit: num(i.profit) })).filter((i) => i.profit != null), asof: String(O.asof || '') } : null,
    estimates: arr(T.projections).filter((p) => isObj(p) && /^ESTIMATE/.test(String(p.label || '')) && num(p.usd) != null)
      .map((p) => ({ id: String(p.id || ''), label: String(p.label), usd: p.usd, typical: num(p.typical), range: isObj(p.range) ? p.range : null, asof: String(p.asof || '') })),
  };
}

/* ------------------------------------------------------------------ months: real (repo) + entered, never sim */
const recurIn = (r, ym) => r.start <= ym && (!r.end || ym <= r.end);
export function months(truth, E, nowS, n) {
  const Rp = repo(truth), En = clean(E), cur = ymOf(etDay(nowS)), list = monthsBack(cur, n || 12);
  return list.map((ym) => {
    const m = { ym, label: monName(ym), payout: 0, mercury: 0, biz: 0, job: 0, other: 0, fees: 0, draft: 0, bizSpend: 0, subs: 0, personal: 0, essentials: 0, entered: false, partial: ym === cur };
    for (const p of Rp.payouts) if (ymOf(p.date) === ym) m.payout += p.usd;
    for (const f of Rp.fees) if (ymOf(f.date) === ym) m.fees += f.usd;
    for (const d of Rp.drafts) if (ymOf(d.date) === ym) m.draft += d.usd;
    for (const i of En.income) if (ymOf(i.date) === ym) { m[i.src] += i.usd; m.entered = true; }
    for (const s of En.spend) if (ymOf(s.date) === ym) { if (s.scope === 'business') m.bizSpend += s.usd; else { m.personal += s.usd; if (s.essential) m.essentials += s.usd; } m.entered = true; }
    for (const r of En.recur) if (recurIn(r, ym)) { if (r.scope === 'business') m.subs += r.usd; else { m.personal += r.usd; if (r.essential || r.kind === 'bill') m.essentials += r.usd; } m.entered = true; }
    m.bizIn = m.payout + m.mercury + m.biz;
    m.allIn = m.bizIn + m.job + m.other;
    m.bizCost = m.fees + m.bizSpend + m.subs;            // money invested in the business (confirmed fees + what you entered)
    m.allOut = m.bizCost + m.personal;
    m.operating = m.bizIn - m.bizCost;                   // business only: payouts + agency revenue - business costs
    m.net = m.allIn - m.allOut;                          // cash flow: everything in - everything out
    for (const k of ['payout', 'mercury', 'biz', 'job', 'other', 'fees', 'draft', 'bizSpend', 'subs', 'personal', 'essentials', 'bizIn', 'allIn', 'bizCost', 'allOut', 'operating', 'net']) m[k] = Math.round(m[k] * 100) / 100;
    return m;
  });
}

/** the page's summary: this month, last month, this year, last year, all time */
export function overview(truth, E, nowS) {
  const Rp = repo(truth), En = clean(E), M = months(truth, En, nowS, 24), cur = M[M.length - 1], prev = M[M.length - 2];
  const yr = cur.ym.slice(0, 4), ly = String(Number(yr) - 1);
  const sum = (rows, k) => Math.round(rows.reduce((a, r) => a + r[k], 0) * 100) / 100;
  const Y = M.filter((m) => m.ym.startsWith(yr)), LY = M.filter((m) => m.ym.startsWith(ly));
  const subs = En.recur.filter((r) => recurIn(r, cur.ym));
  const monthlyRecurBiz = subs.filter((r) => r.scope === 'business').reduce((a, r) => a + r.usd, 0);
  const monthlyRecurPers = subs.filter((r) => r.scope === 'personal').reduce((a, r) => a + r.usd, 0);
  const tax = En.plan.taxPct / 100, ytdOp = sum(Y, 'operating');
  const allFees = Rp.feesTotal != null ? Rp.feesTotal : sum(M, 'fees');
  const enteredBiz = Math.round((En.spend.filter((s) => s.scope === 'business').reduce((a, s) => a + s.usd, 0) + M.reduce((a, m) => a + m.subs, 0)) * 100) / 100;
  return {
    repo: Rp, months: M, cur, prev,
    year: { y: yr, in: sum(Y, 'allIn'), bizIn: sum(Y, 'bizIn'), out: sum(Y, 'allOut'), bizCost: sum(Y, 'bizCost'), operating: ytdOp, net: sum(Y, 'net'), entered: Y.some((m) => m.entered) },
    lastYear: { y: ly, in: sum(LY, 'allIn'), out: sum(LY, 'allOut'), net: sum(LY, 'net'), any: LY.some((m) => m.allIn || m.allOut) },
    paid: Rp.paid,                                                    // real payouts, all time (repo)
    invested: { fees: allFees, drafts: Rp.draftTotal, nDrafts: Rp.drafts.length, entered: enteredBiz, total: Math.round(((allFees || 0) + enteredBiz) * 100) / 100 },
    tradingLossCash: 0,                                               // real cash lost to trading: $0, the trades run on MFFU sim / eval accounts (the fee is the risk)
    recurring: { biz: monthlyRecurBiz, personal: monthlyRecurPers, n: subs.length, any: En.recur.length > 0 },
    taxReserve: { pct: En.plan.taxPct, usd: Math.max(0, Math.round(ytdOp * tax * 100) / 100), base: ytdOp },
    sim: Rp.sim, estimates: Rp.estimates,
  };
}

/** next due date of each recurring bill / subscription from today (ET), soonest first */
export function upcoming(E, nowS, days) {
  const En = clean(E), today = etDay(nowS), [y, m, d] = today.split('-').map(Number), out = [];
  for (const r of En.recur) {
    for (let k = 0; k < 2; k++) {
      const mm = ((m - 1 + k) % 12) + 1, yy = y + Math.floor((m - 1 + k) / 12), last = new Date(Date.UTC(yy, mm, 0)).getUTCDate();
      const due = `${yy}-${String(mm).padStart(2, '0')}-${String(Math.min(r.day, last)).padStart(2, '0')}`;
      if (due < today || !recurIn(r, due.slice(0, 7))) continue;
      const inDays = Math.round((Date.UTC(yy, mm - 1, Math.min(r.day, last)) - Date.UTC(y, m - 1, d)) / (864e5));
      if (inDays <= (days || 31)) { out.push({ id: r.id, label: r.label, usd: r.usd, due, inDays, scope: r.scope, kind: r.kind }); break; }
    }
  }
  return out.sort((a, b) => a.due.localeCompare(b.due));
}

/* ------------------------------------------------------------------ Project Freedom: from REAL income only */
const mean = (a) => (a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0);
export function freedom(truth, E, nowS, over) {
  const En = clean(E), P = { ...En.plan, ...(isObj(over) ? over : {}) }, tax = Math.min(0.7, (num(P.taxPct) ?? DEFAULT_TAX) / 100);
  const all = months(truth, En, nowS, 7), full = all.slice(0, 6);           // the 6 COMPLETE months before this one (this month is partial)
  const l3 = full.slice(-3), inc6 = full.map((m) => m.bizIn), inc3 = l3.map((m) => m.bizIn);
  const avg3 = mean(inc3), avg6 = mean(inc6), with6 = inc6.filter((v) => v > 0).length;
  const sd6 = Math.sqrt(mean(inc6.map((v) => (v - avg6) ** 2))), cv6 = avg6 > 0 ? sd6 / avg6 : null;
  const src6 = { 'MFFU payouts': full.reduce((a, m) => a + m.payout, 0), 'Mercury agency': full.reduce((a, m) => a + m.mercury, 0), 'Other business': full.reduce((a, m) => a + m.biz, 0) };
  const tot6 = Object.values(src6).reduce((a, b) => a + b, 0);
  const top = tot6 > 0 ? Object.entries(src6).sort((a, b) => b[1] - a[1])[0] : null, topShare = top ? top[1] / tot6 : null;
  const recBiz = En.recur.filter((r) => r.scope === 'business' && recurIn(r, ymOf(etDay(nowS)))).reduce((a, r) => a + r.usd, 0);
  const replace = Math.max(num(P.job) || 0, num(P.essentials) || 0), biz = num(P.bizCosts) != null ? num(P.bizCosts) : recBiz;   // business costs: your number, else your business subscriptions
  const hasPlan = replace > 0;
  const need = hasPlan ? Math.round((replace / (1 - tax) + biz) * 100) / 100 : null;   // business income per month, before tax, that replaces the job
  const ess = num(P.essentials), sav = num(P.savings), emer = num(P.emergency);
  const burn = ess != null ? (ess + biz) - (avg3 - tax * Math.max(0, avg3 - biz)) : null;   // a month after leaving: essentials + business costs - what the business leaves after tax
  const runway = sav == null || burn == null ? null : burn <= 0 ? Infinity : sav / burn;
  const parts = [];
  const add = (key, label, pts, max, why) => parts.push({ key, label, pts: Math.round(pts * 10) / 10, max, why });
  add('cover', 'Covers what you need', need ? 40 * Math.min(1, avg3 / need) : 0, 40,
    need ? `Last 3 full months averaged ${money(Math.round(avg3))} a month of real business income; you need ${money(need)} (before ${Math.round(tax * 100)}% tax).` : 'Enter the job income to replace (or your essential expenses) to measure this.');
  add('steady', 'Steady', 10 * (with6 / 6) + (cv6 == null ? 0 : 10 * Math.max(0, 1 - cv6)), 20,
    `Income in ${with6} of the last 6 full months${cv6 == null ? '' : `; it swings ${Math.round(cv6 * 100)}% around its average`}.`);
  add('spread', 'Not all from one source', topShare == null ? 0 : 10 * Math.min(1, (1 - topShare) / 0.5), 10,
    topShare == null ? 'No business income yet, so nothing to spread.' : `${Math.round(topShare * 100)}% came from ${top[0]}${topShare > 0.8 ? ': if it stops, most of the income stops' : ''}.`);
  add('runway', 'Runway after leaving', runway == null ? 0 : 20 * Math.min(1, runway / 12), 20,
    runway == null ? 'Enter your savings and essential expenses.' : runway === Infinity ? 'The business already covers your essentials and its costs.' : `Your savings last about ${runway.toFixed(1)} months at today's real income (12 months = full points).`);
  add('emergency', 'Emergency fund', emer && sav != null ? 10 * Math.min(1, sav / emer) : 0, 10,
    emer && sav != null ? `${money(sav)} of the ${money(emer)} target (${Math.round(Math.min(1, sav / emer) * 100)}%).` : 'Enter your savings and an emergency fund target.');
  const score = Math.round(parts.reduce((a, p) => a + p.pts, 0));
  const covers = !!need && avg3 >= need && avg6 >= need;
  const verdict = !hasPlan ? { word: 'Enter your numbers', tone: 'idle' }
    : covers && score >= 80 ? { word: 'Ready on the numbers', tone: 'good' }
    : covers ? { word: 'Income covers it, the cushion does not yet', tone: 'warn' }
    : score >= 50 ? { word: 'Getting closer', tone: 'warn' } : { word: 'Not yet', tone: 'idle' };
  const Rp = repo(truth);
  return {
    score, parts, verdict, need, replace, tax, bizCosts: biz, avg3, avg6, with6, cv6, topShare, topName: top ? top[0] : null, runway, burn,
    milestone: { target: num(P.milestone) || MILESTONE, pct: Math.min(100, Math.round(avg3 / (num(P.milestone) || MILESTONE) * 1000) / 10) },
    window: { from: full[0].ym, to: full[full.length - 1].ym, months: full.map((m) => ({ ym: m.ym, label: m.label, v: m.bizIn })) },
    notCounted: [
      Rp.sim && Rp.sim.total != null ? { what: 'Open profit on MFFU sim / eval accounts', usd: Rp.sim.total, why: 'not money until a payout reaches your bank; a lost account makes it $0' } : null,
      ...Rp.estimates.map((e) => ({ what: e.label.replace(/^ESTIMATE:\s*/, ''), usd: e.usd, why: 'an ESTIMATE from a backtest, not income' })),
      { what: 'Mercury agency forecasts (sample lead list)', usd: null, why: 'no signed client yet; only money actually received counts' },
    ].filter(Boolean),
  };
}

/** $ for this page: whole dollars from $1,000 up, cents below; '−' for negatives */
export function money(v, sign) {
  const n = num(v); if (n == null) return '—';
  const a = Math.abs(n), s = a >= 1000 || Math.round(a) === a ? Math.round(a).toLocaleString('en-US') : a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return (n < 0 && a >= 0.005 ? '−' : sign && n > 0 ? '+' : '') + '$' + s;
}
