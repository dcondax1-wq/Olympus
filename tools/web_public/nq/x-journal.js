// NQ TRADE JOURNAL (DASH v5 lane "journal", 2026-12-03). Every bot trade as a rich card (newest first): date / time ET, the account's
// public name, side, entry / stop / exit, $ then R, the rule that closed it, time in trade and a mini chart (the real 5-minute bars of that
// day when published, else a clearly labelled SKETCH from entry / stop / exit). Filters (account, bot, win / loss, month) + search.
// Tap a card: a full-screen REPLAY of the trade bar by bar (play / pause / speed / scrub) with entry, stop and target lines and a narrated
// caption built from the bot's own logged steps (replay/<day>.json: "swept Asia high ... -> LIT short at 29,945, stop 29,987.50").
// The rules come from the existing replay engine (replaycore.js: frame, walk, whyTxt, et, cmeDay, nameOf, group); sharecard.js draws the
// Share image (names only). Owner notes per trade live in localStorage ONLY (try/catch; one phone, never uploaded; the UI says so).
// Data (GET only): ../trading/trades.json (the PC's real MFFU trades, src "live"), the PC feed the page already loaded (ctx.feed: ext "at"
// + board.trades, through livecore.trades), replay/<cmeDay>.json for bars + the bots' step log. Demo (?demo=1 / ctx.demo): fixture trades
// stamped DEMO. Real mode shows real trades only, each with its source date. BLITZ / acctc / acctrb* never. Never an account id or digit run.
// Text only through textContent. Safari 16 (ES module like nq.js). Reduced motion: no autoplay, no card motion. Hook: window.NQX.journal.
import * as C from './replaycore.js?v=1';
// livecore.js (the PC feed reader) and sharecard.js (the Share image) load only when needed (V5 speed budget: first screen light)
let L = null;
const loadLive = () => import('./livecore.js?v=4').then((m) => (L = m)).catch(() => null);
const loadCard = () => import('./sharecard.js?v=5');
/** sharecard.js's cleanName, kept here so the list never waits for the share module: digit runs >= 4, firm ids, e-mails go */
function cleanName(s) {
  let t = String(s || '').replace(/\S+@\S+/g, '').replace(/\b[A-Z]{2,8}[-_]?\d{4,}\w*\b/gi, '').replace(/\.{2,}\s*\d+/g, '')
    .replace(/#?\b\d{4,}\b/g, '').replace(/#\s*$/, '').replace(/\s{2,}/g, ' ').trim();
  t = t.replace(/^[-·:,]+|[-·:,]+$/g, '').trim();
  return t.slice(0, 26) || 'Account';
}

const NOTE_KEY = 'nqx.journal.notes.v1';
const HIDE = /blitz|^acctc$|^acct_c$|^acctrb/i;
const REDUCE = (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (_) { return false; } })();
const num = C.num;
const h = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const clear = (el) => { while (el && el.firstChild) el.removeChild(el.firstChild); };
let NF2 = null, NF0 = null;   // cached number formats (toLocaleString makes a new one per call)
const px = (v) => { if (num(v) === null) return '-'; try { return (NF2 || (NF2 = new Intl.NumberFormat('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }))).format(num(v)); } catch (_) { return num(v).toFixed(2); } };
const money = (v) => { const n = num(v); if (n === null) return '-'; const a = Math.round(Math.abs(n)); if (a === 0) return '$0'; let t; try { t = (NF0 || (NF0 = new Intl.NumberFormat('en-US'))).format(a); } catch (_) { t = String(a); } return `${n < 0 ? '-' : '+'}$${t}`; };   // = C.usd(v, true)
const rtxt = (v) => (num(v) === null ? '' : `${v > 0 ? '+' : v < 0 ? '-' : ''}${Math.abs(v).toFixed(2)}R`);
const tone = (v) => (num(v) === null ? '' : Math.round(v) > 0 ? 'pos' : Math.round(v) < 0 ? 'neg' : 'flat');
const dur = (s) => { if (num(s) === null || s < 0) return '-'; const m = Math.round(s / 60); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, '0')}`; };
const ago = (t) => { const s = Date.now() / 1000 - t; if (!(s >= 0)) return ''; if (s < 3600) return `${Math.max(1, Math.round(s / 60))} min ago`; if (s < 86400 * 2) return `${Math.round(s / 3600)} h ago`; return `${Math.round(s / 86400)} days ago`; };
const idle = (fn) => (typeof requestIdleCallback === 'function' ? requestIdleCallback(fn, { timeout: 400 }) : setTimeout(fn, 16));
const addDays = (day, n) => { const d = new Date(`${day}T12:00:00Z`); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
/* v8 perf: one cached formatter each (a new Intl.DateTimeFormat per call cost ~70 ms per build at 4x CPU) */
const FMT = {}; const fmt = (k, o) => FMT[k] || (FMT[k] = (() => { try { return new Intl.DateTimeFormat('en-US', o); } catch (_) { return null; } })());
const memo = (f) => { const m = new Map(); return (k) => { if (m.has(k)) return m.get(k); const v = f(k); if (m.size > 4000) m.clear(); m.set(k, v); return v; }; };
const ET_P = { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23', weekday: 'short' };
const etOf = memo((v) => { const F = fmt('et', ET_P); if (!F || typeof F.formatToParts !== 'function') return C.et(v); try { const p = {}; for (const x of F.formatToParts(new Date(v * 1000))) p[x.type] = x.value; return { day: `${p.year}-${p.month}-${p.day}`, hm: `${p.hour}:${p.minute}`, wd: p.weekday, md: `${+p.month}/${+p.day}` }; } catch (_) { return C.et(v); } });
const et = (t) => (num(t) === null ? null : etOf(Math.floor(num(t))));
const cmeDay = (t) => (num(t) === null ? '' : (et(num(t) + 7 * 3600) || {}).day || '');   // 17:00 ET rolls to the next CME day (same rule as replaycore)
setTimeout(() => { et(Date.now() / 1000); setTimeout(() => { shortDay('2026-01-02'); monthName('2026-01'); px(1); money(1); }, 0); }, 0);   // the first time-zone formatter costs ~40 ms at 4x CPU: pay it in its own task while the fetch runs
const fmtDay = (k, o) => memo((day) => { const F = fmt(k, { ...o, timeZone: 'UTC' }); try { return F ? F.format(new Date(`${day}T12:00:00Z`)) : day; } catch (_) { return day; } });
const shortDay = fmtDay('sd', { month: 'short', day: 'numeric' });
const monthKey = (day) => String(day || '').slice(0, 7);
const monthName0 = fmtDay('mn', { month: 'short', year: 'numeric' }); const monthName = (k) => monthName0(`${k}-15`);
const longDay = fmtDay('ld', { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' });
/** a public account name: no digit runs, no ids, never BLITZ */
export function label(s) { const t = cleanName(String(s || '').replace(/\.{2,}\s*\d*/g, '')); return HIDE.test(t) ? '' : t; }
/** the plan names without a stage (the stage comes from the data at trade time: stageAt) */
const BASE = { '50k': '50K', '25k2': '25K #2', rapid: 'Rapid 25K', atlas: 'ATLAS 25K' };
const baseName = (k, fallback) => BASE[k] || (/^rapid\d$/.test(k) ? `Rapid 25K #${k.slice(5)}` : fallback);
const LIFE_K = { atlas: 'atlas', lit: '50k', mffu50k_eval: '50k', rapid: 'rapid', 'x:b25k_2': '25k2', b25k_2: '25k2' };
/**
 * each account's stage from the PC feed: life.acc (stage now) + mf.a (sd = the start day of that account; a "funded" account's start = its
 * funded day). {k: {stage, funded}}. A trade before the funded day was the eval; unknown = no stage shown.
 */
export function stages(lite) {
  const out = {}, L0 = lite && typeof lite === 'object' ? lite : {};
  const acc = L0.life && L0.life.acc && typeof L0.life.acc === 'object' ? L0.life.acc : {};
  for (const id of Object.keys(acc)) { const k = LIFE_K[id] || C.nameOf(id).k; const st = String((acc[id] || {}).stage || '').toLowerCase(); if (k !== 'other' && (st === 'eval' || st === 'funded')) out[k] = { stage: st, funded: null }; }
  const mf = L0.mf && Array.isArray(L0.mf.a) ? L0.mf.a : [];
  for (const a of mf) {
    if (!a || !a.id) continue; const k = LIFE_K[a.id] || C.nameOf(a.id).k; if (k === 'other') continue;
    const funded = /funded/i.test(String(a.nm || '')), sd = /^\d{4}-\d{2}-\d{2}$/.test(String(a.sd || '')) ? a.sd : null;
    out[k] = out[k] || { stage: funded ? 'funded' : '', funded: null };
    if (funded && sd) { out[k].stage = 'funded'; out[k].funded = sd; }
    const ft = num(a.ft); if (funded && ft) { out[k].stage = 'funded'; out[k].fundedT = ft; }   // a funded-start time, when the PC sends one
  }
  return out;
}
/** the stage at the trade: eval accounts were always evals; a funded account was an eval up to and on its funded day; else '' */
export function stageAt(info, day, t) {
  if (!info) return '';
  if (info.stage === 'funded' && info.fundedT && num(t) !== null) return t > info.fundedT ? 'funded' : 'eval';
  if (info.stage === 'eval') return 'eval';
  // the funded day itself belongs to the eval (that day's trade is the one that passed it: 11-17 ATLAS +$1,792 cleared the target);
  // funded = strictly after it, or after a funded-start time when the feed sends one (info.fundedT)
  if (info.stage === 'funded') return info.fundedT ? null : info.funded ? (day > info.funded ? 'funded' : 'eval') : '';
  return '';
}
/** the same account under one public name in both sources (the replay engine's names: 50K eval, 25K #2 eval, Rapid 25K, ATLAS funded) */
export function acctKey(id, an, bot) {
  const n = C.nameOf(id); if (n.k !== 'other') return n.k;
  const s = String(an || '');
  // a Rapid's name first (w8-rapidtonight-rt): 'Rapid EOD 25K #2' also matches the 25K #2 rule below, and an ATLAS trade on a Rapid is that Rapid's
  const rn = /rapid[^#]*#\s*([23])\b/i.exec(s); if (rn) return `rapid${rn[1]}`;   // w8-rapidtonight: 'Rapid EOD 25K #2 / #3' never merge into the 1st Rapid
  if (/rapid/i.test(s)) return 'rapid';
  if (/atlas/i.test(s) || bot === 'ATLAS') return 'atlas';
  if (/50k/i.test(s)) return '50k';
  if (/25k\s*#?2/i.test(s)) return '25k2';
  return 'other';
}
/** the upload's own account, from its row id (live.<account>.<day>_...): its "acct" field is only the bot family (zlarior / atlas), so
 *  z50k + 25K #2 (and Rapid + ATLAS) would share a key and merge into one row (QA 2026-12-03: Dec 2 02:30 counted $338 twice) */
export function idKey(id) {
  const s = String(id || '').split('.')[1] || '';
  if (!s) return '';
  if (/^(z50k|mffu50k|lit$)/i.test(s)) return '50k';
  if (/25k_?2|^fresh25/i.test(s)) return '25k2';
  const r = /^rapid(?:25)?[_-]?(\d)?x?$/i.exec(s); if (r) return 'rapid' + (r[1] && r[1] !== '1' ? r[1] : '');
  if (/^atlas/i.test(s)) return 'atlas';
  return '';
}
export function pubName(id, an, bot) {
  const n = C.nameOf(id); if (n.k !== 'other') return n.name;
  const s = String(an || '');
  if (/zlarior|50k/i.test(s)) return '50K eval';
  if (/atlas/i.test(s) && /fund/i.test(s)) return 'ATLAS funded';
  return label(s) || (bot === 'ATLAS' ? 'ATLAS funded' : 'Account');
}
/** win / loss / flat by $ (R when no $) */
export function result(t) { const v = num(t.usd) !== null ? Math.round(t.usd) : num(t.r) !== null ? Math.round(t.r * 10) : null; return v === null ? 'open' : v > 0 ? 'win' : v < 0 ? 'loss' : 'flat'; }

/* =========================================================================================== data: real */
/** trades.json -> journal rows: src "live" only (the PC's real MFFU fills), names cleaned, BLITZ never */
export function fromTradesJson(d) {
  const T = d && Array.isArray(d.trades) ? d.trades : [], out = [];
  const up = (d && d.upto) || {}, built = d && num(d.cloud_t);
  for (const r of T) {
    if (!r || r.src !== 'live' || num(r.t) === null || num(r.e) === null) continue;
    if (HIDE.test(String(r.acct || '')) || HIDE.test(String(r.ak || '')) || HIDE.test(String(r.an || ''))) continue;
    const bot = /atlas/i.test(r.bot) ? 'ATLAS' : 'LIT', dir = /short/i.test(r.side) ? -1 : 1;
    out.push({ id: `tj.${r.id || r.t}`, t: num(r.t), xt: num(r.xt), dir, side: dir === 1 ? 'long' : 'short', bot, member: String(r.m || '').slice(0, 8),
      k: idKey(r.id) || acctKey(r.acct, r.an, bot), acct: '', qty: num(r.q), entry: num(r.e), stop: num(r.s), target: num(r.tg),
      exit: num(r.x), usd: num(r.usd), r: num(r.r), why: String(r.k || '').toUpperCase(), risk: num(r.risk), open: num(r.xt) === null,
      src: 'upload', srcDay: up[bot === 'ATLAS' ? 'live_atlas' : 'live_lit'] || r.day || '', srcT: built });
  }
  return out;
}
/** the PC feed (ext "at" + board.trades + chart post) -> journal rows, one per account, through the replay engine's own grouping */
export function fromFeed(lite, bars) {
  if (!lite || typeof lite !== 'object' || !L) return [];
  let rows = [];
  try { rows = L.trades(lite, bars || null); } catch (_) { return []; }
  const sigs = C.group(rows), out = [], ft = num(lite.t);
  for (const g of sigs) for (const a of g.accts) {
    if (HIDE.test(a.k) || a.k === 'other') continue;
    const bot = g.bot === 'ATLAS' ? 'ATLAS' : 'LIT', botKnown = !!g.bot;
    const rk = C.riskUsd(a, g);
    out.push({ id: `fd.${a.k}.${Math.round(a.t || g.t)}`, t: a.t || g.t, xt: a.xt, dir: g.dir, side: g.side, bot, member: g.member || a.member || '',
      k: a.k, acct: '', botKnown, qty: a.qty, entry: a.entry ?? g.entry, stop: g.stop ?? a.stop, target: g.target ?? a.target, exit: num(a.exit), usd: a.usd,
      r: C.rOf(a, g), why: a.why, risk: rk, open: a.open, src: 'feed', srcDay: ft ? (et(ft) || {}).day || '' : '', srcT: ft });
  }
  return out;
}
/** week_review.json (the site build's book of every live trade per account, weekly) -> journal rows; {rows, days} (days = the days it covers) */
const WR_K = { z50k: '50k', mffu50k_eval: '50k', z25k2: '25k2', b25k_2: '25k2', atlas25: 'atlas', atlas25f: 'atlas', atlas: 'atlas', rapid: 'rapid', rapid25: 'rapid', rapid2: 'rapid2', rapid3: 'rapid3' };   // w8-rapidtonight: the 2nd / 3rd Rapid EOD 25K keep their own rows
export function fromWeekReview(d) {
  const rows = [], days = new Set();
  for (const w of (d && Array.isArray(d.weeks) ? d.weeks : [])) {
    for (const dd of (w && Array.isArray(w.days) ? w.days : [])) if (dd && /^\d{4}-\d{2}-\d{2}$/.test(dd.d) && dd.state !== 'future') days.add(dd.d);
    for (const a of (w && Array.isArray(w.accounts) ? w.accounts : [])) {
      const k = WR_K[String((a && a.id) || '').toLowerCase()]; if (!k || HIDE.test(String(a.id || '')) || HIDE.test(String(a.name || ''))) continue;
      for (const t of (Array.isArray(a.trades) ? a.trades : [])) {
        if (!t || (t.mode && t.mode !== 'live') || num(t.in_t) === null || num(t.usd) === null) continue;
        const dir = /short/i.test(t.side) ? -1 : 1, bot = /atlas/i.test(t.bot) ? 'ATLAS' : 'LIT';
        const io = /^(\d\d):(\d\d)$/.exec(t.in_hm || ''), oo = /^(\d\d):(\d\d)$/.exec(t.out_hm || '');
        const mins = io && oo ? ((+oo[1] * 60 + +oo[2]) - (+io[1] * 60 + +io[2]) + 1440) % 1440 : null;
        rows.push({ id: `wr.${k}.${t.in_t}`, k, acct: '', t: num(t.in_t), xt: mins !== null ? num(t.in_t) + mins * 60 : null, dir, side: dir === 1 ? 'long' : 'short', bot, member: '',
          qty: num(t.qty), entry: num(t.entry), stop: num(t.stop), target: num(t.target), exit: null, usd: num(t.usd), r: num(t.r), why: String(t.exit || '').toUpperCase(),
          risk: null, open: false, src: 'review', srcDay: String(d.today || (d.built || '').slice(0, 10)), srcT: num(d.built_t) });
      }
    }
  }
  return { rows, days };
}
/** both sources merged: the same account + side + entry within 2 min = one trade (the feed's fuller / newer row wins the gaps) */
export function merge(...lists) {
  const keep = [];
  const acctK = (s) => String(s || '').toLowerCase().replace(/[^a-z0-9#]/g, '').replace(/zlarior|eval|funded|25k$/g, (m) => (m === '25k' ? m : ''));
  for (const t of [].concat(...lists).filter((x) => x && num(x.t) !== null).sort((a, b) => a.t - b.t)) {
    // a weekly-review row is matched by time + side + $ (its account names can differ from the fills'); the rest by time + side + account
    const rv = (x) => (x.src === 'review') !== (t.src === 'review');   // exactly one side from the book: two book rows (combo copies) keep their accounts
    const k = keep.find((x) => x.dir === t.dir && Math.abs(x.t - t.t) <= 120 && (rv(x)
      ? num(x.usd) !== null && num(t.usd) !== null && Math.abs(x.usd - t.usd) < 1
      : (x.k ? x.k === t.k : acctK(x.acct) === acctK(t.acct))));
    if (k && k.src === 'review' && t.src !== 'review') { k.k = t.k; k.src = t.src; k.srcDay = t.srcDay; k.srcT = t.srcT; k.id = t.id; if (t.botKnown) { k.bot = t.bot; k.member = t.member || k.member; } k.entry = t.entry ?? k.entry; k.exit = t.exit ?? k.exit; k.qty = t.qty ?? k.qty; }   // the fill's account + source
    if (k && t.src === 'review' && k.botKnown === false) { k.bot = t.bot; k.botKnown = true; }   // the fill did not name its bot: the review does
    if (!k) { keep.push({ ...t }); continue; }
    for (const f of ['xt', 'qty', 'entry', 'stop', 'target', 'exit', 'usd', 'r', 'why', 'risk', 'member']) if (k[f] == null || k[f] === '') k[f] = t[f];
    if (num(t.exit) !== null && t.src === 'feed') k.exit = t.exit;   // the bot's fill (the chart post) beats anything else
    if (k.xt != null) k.open = false;
  }
  return keep.sort((a, b) => b.t - a.t);
}
/** finish a row: CME day, month, the $ one R is, the exit price when only $ is known, the haystack for search */
export function finish(t, st) {
  const p = et(t.t) || {};
  t.day = cmeDay(t.t) || p.day || ''; t.etDay = p.day || t.day;
  if (!t.acct && t.k) { const sg = stageAt((st || {})[t.k], t.etDay, t.t) || ''; t.stage = sg; t.acct = t.k === 'other' ? '' : `${baseName(t.k, 'Account')}${sg ? ' ' + sg : ''}`; } t.hm = p.hm || ''; t.wd = p.wd || ''; t.month = monthKey(t.etDay);
  const pts = num(t.entry) !== null && num(t.stop) !== null ? Math.abs(t.entry - t.stop) : null;
  if (num(t.risk) === null && pts && num(t.qty) !== null) t.risk = pts * t.qty * C.PT_USD;
  if (num(t.r) === null && num(t.usd) !== null && num(t.risk)) t.r = t.usd / t.risk;
  if (num(t.exit) === null && !t.open && num(t.r) !== null && pts) t.exit = Math.round((t.entry + t.dir * t.r * pts) * 4) / 4, t.exitEst = true;
  if (!t.why && !t.open && num(t.exit) !== null && pts) {        // no rule sent: read it off the price (stop / target / breakeven), marked
    const tick = 1.0;
    if (num(t.stop) !== null && (t.exit - t.stop) * t.dir <= tick) t.why = 'STOP';
    else if (num(t.target) !== null && (t.exit - t.target) * t.dir >= -tick) t.why = 'TARGET';
    else if (Math.abs(t.exit - t.entry) <= tick) t.why = 'BE';
    if (t.why) t.whyEst = true;
  }
  t.pts = pts; t.res = result(t);
  t.hay = [t.etDay, t.hm, t.wd, t.acct, t.stage || '', t.bot, t.member, t.side, C.whyTxt(t.why), t.res, monthName(t.month)].join(' ').toLowerCase();
  return t;
}

/* =========================================================================================== data: demo fixtures */
const ET0 = (y, m, d, hh, mm) => { // an ET wall clock to epoch (EST in winter, EDT before Nov 1): good enough for fixtures
  const off = (m > 3 && m < 11) || (m === 3 && d >= 8) || (m === 11 && d < 1) ? 4 : 5; return Date.UTC(y, m - 1, d, hh + off, mm) / 1000; };
const DEMO = [
  // [y, m, d, hh, mm, bot, member, acct, side, entry, stop, exitR, why, mins, qty, sweep]
  [2026, 12, 2, 2, 30, 'ATLAS', 'MACD', 'ATLAS funded 25K', 'long', 25600, 25578.75, 8, 'TARGET', 100, 2, 'the London open low'],
  [2026, 12, 2, 2, 30, 'ATLAS', 'MACD', '50K eval', 'long', 25600, 25578.75, 7.97, 'TARGET', 100, 3, 'the London open low'],
  [2026, 12, 1, 9, 42, 'LIT', '', '50K eval', 'short', 25810.5, 25842.25, -1.02, 'STOP', 34, 4, 'the overnight high'],
  [2026, 11, 26, 3, 15, 'LIT', '', '50K eval', 'long', 25040, 25011.75, 4.1, 'TARGET', 141, 4, 'the overnight low'],
  [2026, 11, 24, 8, 5, 'ATLAS', 'EMA', 'ATLAS funded 25K', 'short', 25390.25, 25431.5, 0, 'BE', 62, 2, 'the Asia high'],
  [2026, 11, 20, 4, 10, 'LIT', '', '25K #2 eval', 'short', 24820.75, 24851, 2.6, 'TIME', 205, 2, 'the Tokyo high'],
  [2026, 11, 18, 10, 20, 'ATLAS', 'S/R', 'ATLAS funded 25K', 'long', 24710, 24688.5, -1, 'STOP', 18, 2, 'the opening-range low'],
  [2026, 11, 13, 6, 40, 'LIT', '', '50K eval', 'long', 25155.5, 25120.25, 8, 'TARGET', 188, 3, 'the Asia low and equal lows'],
  [2026, 10, 30, 3, 50, 'LIT', '', '50K eval', 'short', 26040, 26079.75, -1.01, 'STOP', 51, 3, 'the Frankfurt high'],
  [2026, 10, 28, 9, 55, 'ATLAS', 'MACD', 'ATLAS funded 25K', 'long', 25880.25, 25850, 1.5, 'CUT', 96, 2, 'the prior-day low'],
];
function rng(seed) { let s = seed >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
/** demo bars that walk: drift up to the sweep, take it by a few ticks, the entry, then the trade's own path to its exit */
function demoBars(t, xt, dir, entry, stop, exit, seed) {
  const R = rng(seed), risk = Math.abs(entry - stop), out = [];
  const t0 = Math.floor(t / 300) * 300 - 14 * 300, t1 = Math.floor(xt / 300) * 300 + 8 * 300;
  const sweepX = stop + dir * 0.25 * 1;                     // the sweep extreme: 1 tick inside the stop (the stop sits 1 tick beyond)
  const way = [[t0, entry + dir * risk * 0.9], [t - 1500, entry + dir * risk * 0.3], [t - 600, sweepX], [t, entry], [t + (xt - t) * 0.35, entry + (exit - entry) * 0.45 - dir * risk * 0.25],
    [xt, exit], [t1, exit + dir * risk * 0.4 * (R() - 0.3)]];
  let prev = way[0][1];
  for (let b = t0; b <= t1; b += 300) {
    let k = 0; while (k < way.length - 2 && way[k + 1][0] <= b) k++;
    const [a0, p0] = way[k], [a1, p1] = way[k + 1], f = Math.max(0, Math.min(1, (b + 300 - a0) / Math.max(300, a1 - a0)));
    const c = p0 + (p1 - p0) * f + (R() - 0.5) * risk * 0.22, o = prev;
    let hi = Math.max(o, c) + R() * risk * 0.16, lo = Math.min(o, c) - R() * risk * 0.16;
    if (b <= t - 600 && b + 300 > t - 600) { if (dir === 1) lo = sweepX; else hi = sweepX; }            // the sweep bar
    if (b >= t) { if (dir === 1) lo = Math.max(lo, stop + 0.5); else hi = Math.min(hi, stop - 0.5); }      // after the entry: the stop holds ...
    if (b + 300 > xt && b <= xt) { if (exit === stop || (dir === 1 ? exit < entry - risk * 0.9 : exit > entry + risk * 0.9)) { if (dir === 1) lo = Math.min(lo, exit); else hi = Math.max(hi, exit); } else { hi = Math.max(hi, exit); lo = Math.min(lo, exit); } }
    const q = (v) => Math.round(v * 4) / 4;
    out.push([b, q(o), q(hi), q(lo), q(c)]); prev = c;
  }
  return out;
}
export function demoTrades() {
  return DEMO.map((d, i) => {
    const [y, m, dd, hh, mm, bot, member, acct, side, entry, stop, xr, why, mins, qty, sweep] = d;
    const dir = side === 'long' ? 1 : -1, t = ET0(y, m, dd, hh, mm), xt = t + mins * 60, risk = Math.abs(entry - stop);
    const exit = Math.round((entry + dir * xr * risk) * 4) / 4, target = Math.round((entry + dir * (bot === 'LIT' ? 8 : 8) * risk) * 4) / 4;
    const usd = Math.round((exit - entry) * dir * qty * C.PT_USD - 2.5 * qty);
    const bars = demoBars(t, xt, dir, entry, stop, exit, 7 + i * 31);
    const steps = bot === 'LIT' ? [
      { t: t - 600, text: `Price swept ${sweep} by 3 ticks: the sweep a ${side} needs (LIT step 2)` },
      { t: t - 300, text: 'displacement + the 5m CISD closed back through: the setup is on (LIT steps 4-5)' }]
      : [{ t: t - 600, text: `ATLAS ${member}: ${sweep} tested, the signal bar closed back inside` }];
    return { id: `demo.${i}`, t, xt, dir, side, bot, member, acct, qty, entry, stop, target, exit, usd, r: usd / (risk * qty * C.PT_USD), why, risk: risk * qty * C.PT_USD,
      open: false, src: 'demo', srcDay: 'fixture', bars, steps, sweep };
  });
}

/* =========================================================================================== bars + the bot's step log */
const DAYS = new Map();   // day -> Promise<{bars, events} | null>
function getJSON(url) {
  const ac = typeof AbortController === 'function' ? new AbortController() : null, tm = ac ? setTimeout(() => ac.abort(), 9000) : 0;
  return fetch(url, { cache: 'no-cache', ...(ac ? { signal: ac.signal } : {}) }).then((r) => (r.ok ? r.json() : null)).catch(() => null).finally(() => clearTimeout(tm));
}
function dayData(S, day) {
  if (!day) return Promise.resolve(null);
  if (S.candles && S.candles.length) {        // the page's own recent 5-min bars cover days the replay files do not have yet
    const key = `${day}|c`;
    if (!DAYS.has(key)) DAYS.set(key, rawDay(S, day).then((d) => { const bars = C.mergeBars(d ? d.bars : [], S.candles); return bars.length ? { bars, events: d ? d.events : [] } : null; }));
    return DAYS.get(key);
  }
  return rawDay(S, day);
}
function rawDay(S, day) {
  if (!DAYS.has(day)) {
    const known = !S.replayIdx || S.replayIdx.has(day);
    DAYS.set(day, known ? getJSON(new URL(`replay/${day}.json`, S.base).href).then((d) => (d && Array.isArray(d.bars) ? { bars: d.bars, events: Array.isArray(d.events) ? d.events : [] } : null)) : Promise.resolve(null));
  }
  return DAYS.get(day);
}
/** the trade's bars window (replaycore.frame) or null */
function frameOf(t, bars) {
  if (!bars || !bars.length) return null;
  const F = C.frame({ t: t.t, xt: t.xt, dir: t.dir, entry: t.entry, stop: t.stop, target: t.target }, bars, 12, 6);
  return F.bars.length >= 4 ? F : null;
}
/** the bot's logged steps for this trade (the replay day's LIT setup whose entry is the nearest, same side; ATLAS: same member) */
export function stepsFor(t, events) {
  const E = Array.isArray(events) ? events : [];
  const ent = E.filter((e) => e.kind === 'entry' && e.side === t.side && (t.bot === 'ATLAS' ? e.bot === 'ATLAS' : e.bot === 'LIT') && Math.abs(e.t - t.t) <= 20 * 60)
    .sort((a, b) => Math.abs(a.t - t.t) - Math.abs(b.t - t.t))[0];
  if (!ent) return [];
  return E.filter((e) => e.id === ent.id && e.kind === 'step' && e.t <= t.t + 60).map((e) => ({ t: e.t, text: String(e.text || '').slice(0, 160) }));
}
/** "Price swept the Asia high, Tokyo high" from the bot's step-2 line */
function sweepOf(steps) {
  const s = (steps || []).find((x) => /swept/i.test(x.text)); if (!s) return '';
  const m = /swept\s+(.+?)(?::|\(|$)/i.exec(s.text); return m ? m[1].trim() : '';
}

/** the VIX band label (the brain's bands) */
const vixBand = (v) => (v < 15 ? 'VIX <15' : v < 20 ? 'VIX 15-20' : v < 25 ? 'VIX 20-25' : 'VIX 25+');
/**
 * "what the bot saw" at the fill, from logged fields only (— when missing, never made up): model state (the bot's last logged step
 * before the fill, or the PC's live words for an open trade), the sweep (LIT's stop sits 1 tick beyond the swept extreme, so the extreme
 * = stop -/+ 1 tick), the VIX band (the last published VIX close before the trade's day, <= 4 days back: ports.json's 30 days +
 * brief.json; none older = —), R (stop size, $ at risk, room to the target, the result). vix = [[date, close], ..] sorted, or null.
 */
export function botSaw(t, vix, live) {
  const rows = [], lit = t.bot !== 'ATLAS';
  const st = (t.steps || []).filter((x) => x.t <= t.t + 60), last = st[st.length - 1];
  const ms = last ? String(last.text).replace(/^swept/i, 'Swept') : t.open && live ? String(live) : '';
  rows.push({ k: 'MODEL STATE', v: ms ? (ms.length > 90 ? ms.slice(0, 89) + '…' : ms) : '—' });
  const sw = t.sweep || sweepOf(t.steps), lvl = lit && num(t.stop) !== null && num(t.entry) !== null ? t.stop + t.dir * 0.25 : null;
  rows.push({ k: 'SWEEP', v: sw || lvl !== null ? `${sw ? sw.split(',')[0].trim() : t.dir === 1 ? 'Swept low' : 'Swept high'}${lvl !== null ? ` @ ${px(lvl)}` : ''}` : '—' });
  let vb = '—';
  const prev = Array.isArray(vix) ? vix.filter((r) => r[0] < t.etDay).pop() : null;   // the last close BEFORE the trade's day (the bot sizes on yesterday's)
  const vd = prev ? Math.round((Date.parse(`${t.etDay}T12:00:00Z`) - Date.parse(`${prev[0]}T12:00:00Z`)) / 864e5) : null;
  if (vd !== null && vd >= 1 && vd <= 4) vb = `${vixBand(prev[1])} · ${prev[1].toFixed(2)} (close ${shortDay(prev[0])})`;
  rows.push({ k: 'VIX BAND', v: vb });
  const rk = [];
  if (t.pts) rk.push(`stop ${t.pts.toFixed(2)} pts`);
  if (num(t.risk) !== null) rk.push(`${money(t.risk).replace('+', '')} risk`);
  if (num(t.target) !== null && num(t.entry) !== null && t.pts) { const tr = Math.abs(t.target - t.entry) / t.pts; rk.push(`target ${tr.toFixed(1)}R${lit && tr >= 7.95 ? ' (banked at 8R)' : ''}`); }
  if (!t.open && num(t.r) !== null) rk.push(`result ${rtxt(t.r)}`);
  rows.push({ k: 'R', v: rk.length ? rk.join(' · ') : '—', tone: t.open ? '' : tone(t.usd) });
  return rows;
}
/** the age of a trade row's source: "upload to 2026-11-27 · 6 d old" */
export function sawAge(t, now) {
  const src = t.src === 'demo' ? 'DEMO fixture' : t.src === 'feed' ? 'PC feed' : t.src === 'review' ? 'weekly review' : 'upload';
  const d = Math.floor(((now || Date.now() / 1000) - t.t) / 86400);
  return t.src === 'demo' ? 'DEMO fixture · not a real trade' : `${src} ${t.srcDay || ''} · trade ${d < 1 ? 'today' : d === 1 ? '1 d ago' : d + ' d ago'}`.replace('  ', ' ');
}

/* =========================================================================================== narration */
/** the caption at time `at` (null = the end): before the entry the setup, then the entry line, open R / $, the exit line */
export function caption(t, at, closePx) {
  const pts = t.pts || 0, who = t.bot === 'ATLAS' ? `ATLAS${t.member ? ' ' + t.member : ''}` : 'LIT';
  const sw = t.sweep || sweepOf(t.steps);
  const entryLine = `${sw ? `Price swept ${sw} → ` : ''}${who} ${t.side} at ${px(t.entry)}, stop ${px(t.stop)}${t.bot === 'LIT' && sw ? (t.dir === 1 ? ' (1 tick under the sweep)' : ' (1 tick over the sweep)') : ''}${pts ? `, ${pts.toFixed(2)} pts` : ''}${num(t.risk) ? ` = ${money(t.risk).replace('+', '')} at risk` : ''}.`;
  if (at !== null && at < t.t) {
    const seen = (t.steps || []).filter((s) => s.t <= at);
    return seen.length ? seen[seen.length - 1].text.replace(/^swept/i, 'Price swept') : `Before the trade: ${who} is watching for its setup.`;
  }
  const done = at === null || (t.xt !== null && at >= t.xt);
  if (!done) {
    if (num(closePx) === null || !pts) return entryLine;
    const r = (closePx - t.entry) * t.dir / pts, u = num(t.risk) !== null ? r * t.risk : null;
    return `In the trade: ${rtxt(r)}${u !== null ? ` (${money(u)})` : ''} open at ${px(closePx)}. ${t.target ? `Target ${px(t.target)}.` : ''}`;
  }
  if (t.open) return `Still open. ${entryLine}`;
  return `Out at ${t.exitEst ? '~' : ''}${px(t.exit)}${t.exitEst ? ' (~ estimate: no fill reported, from the $ and R)' : ''} by ${C.whyTxt(t.why)}: ${money(t.usd)} (${rtxt(t.r)}) after ${dur(t.xt - t.t)}.`;
}

/* =========================================================================================== drawing */
const COL = { bg: '#04030a', grid: 'rgba(157,89,238,.10)', up: '#77db89', dn: '#ff5d6c', ink: '#f4effb', dim: '#a99cc2', gold: '#f1c14b', vio: '#9d59ee', red: '#ff5d6c' };
function setup(cv) {
  const dpr = Math.min(2, window.devicePixelRatio || 1), W = Math.max(120, cv.clientWidth || 300), H = Math.max(60, cv.clientHeight || 90);
  if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
  const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H); return { g, W, H };
}
/** the sketch path when no bars are published: entry -> a wobble -> the exit (straight, honest, labelled) */
function sketchPath(t) {
  const pts = t.pts || Math.abs((t.exit ?? t.entry) - t.entry) || 10, ex = num(t.exit) ?? t.entry;
  return [[0, t.entry + t.dir * pts * 0.15], [0.12, t.entry], [0.4, t.entry + (ex - t.entry) * 0.35 - t.dir * pts * 0.3], [0.7, t.entry + (ex - t.entry) * 0.75], [1, ex]];
}
/**
 * draw a trade: bars (candles, up to playhead p = fractional bar index) or the sketch (p in 0..1 of the path).
 * mini = the card thumbnail (no text but the SKETCH tag).
 */
function drawTrade(cv, t, F, p, mini) {
  const { g, W, H } = setup(cv);
  if (num(t.entry) === null) {        // the book has the trade's $ but no prices: say so, draw nothing made up
    g.fillStyle = COL.bg; g.fillRect(0, 0, W, H); g.fillStyle = COL.dim; g.font = `700 ${mini ? 11 : 13}px system-ui, sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText('no prices published for this trade', W / 2, H / 2); return null;
  }
  const padL = mini ? 4 : 8, padR = mini ? 4 : 8, padT = mini ? 6 : 34, padB = mini ? 6 : 22;
  const B = F ? F.bars : null;
  let lo = Infinity, hi = -Infinity;
  const take = (v) => { if (num(v) !== null) { lo = Math.min(lo, v); hi = Math.max(hi, v); } };
  if (B) for (const b of B) { take(b[2]); take(b[3]); } else for (const q of sketchPath(t)) take(q[1]);
  take(t.entry); take(t.stop); take(t.exit);
  if (num(t.target) !== null && (!mini || Math.abs(t.target - t.entry) < (hi - lo) * 1.6)) take(t.target);
  if (!(hi > lo)) { hi = (t.entry || 1) + 1; lo = (t.entry || 1) - 1; }
  const pad = (hi - lo) * 0.08; hi += pad; lo -= pad;
  const y = (v) => padT + (hi - v) / (hi - lo) * (H - padT - padB);
  const n = B ? B.length : 1, cw = (W - padL - padR) / Math.max(1, n), x = (i) => padL + (i + 0.5) * cw;
  // background + grid
  g.fillStyle = COL.bg; g.fillRect(0, 0, W, H);
  g.strokeStyle = COL.grid; g.lineWidth = 1;
  for (let k = 1; k < 4; k++) { const yy = Math.round(padT + k * (H - padT - padB) / 4) + 0.5; g.beginPath(); g.moveTo(0, yy); g.lineTo(W, yy); g.stroke(); }
  // zones: risk (red) and reward (mint) from the entry bar on
  const ex0 = B ? x(F.entryI) - cw / 2 : padL + (W - padL - padR) * 0.12;
  if (num(t.stop) !== null) { g.fillStyle = 'rgba(255,93,108,.10)'; g.fillRect(ex0, Math.min(y(t.entry), y(t.stop)), W - padR - ex0, Math.abs(y(t.stop) - y(t.entry))); }
  if (num(t.target) !== null) { g.fillStyle = 'rgba(119,219,137,.08)'; g.fillRect(ex0, Math.min(y(t.entry), y(t.target)), W - padR - ex0, Math.abs(y(t.target) - y(t.entry))); }
  // level lines
  const line = (v, col, dash, tag) => {
    if (num(v) === null) return; const yy = Math.round(y(v)) + 0.5;
    g.save(); g.strokeStyle = col; g.lineWidth = mini ? 1 : 1.25; g.setLineDash(dash); g.beginPath(); g.moveTo(padL, yy); g.lineTo(W - padR, yy); g.stroke(); g.restore();
    if (!mini && tag) tags.push({ s: `${tag} ${px(v)}`, col, y: Math.max(2, Math.min(H - 18, yy - 8)) });
  };
  const tags = [];
  line(t.target, COL.up, [6, 4], 'TGT'); line(t.stop, COL.red, [4, 3], 'STOP'); line(t.entry, COL.gold, [], 'ENTRY');
  tags.sort((p, q) => p.y - q.y);
  for (let k = 1; k < tags.length; k++) if (tags[k].y < tags[k - 1].y + 18) tags[k].y = tags[k - 1].y + 18;
  for (let k = tags.length - 1; k >= 0; k--) if (tags[k].y > H - 18) { tags[k].y = H - 18; if (k && tags[k - 1].y > tags[k].y - 18) tags[k - 1].y = tags[k].y - 18; }
  const drawTags = () => { for (const L of tags) {
    g.font = '800 11px system-ui, sans-serif'; const tw = g.measureText(L.s).width + 10;
    g.fillStyle = 'rgba(0,0,0,.8)'; g.fillRect(W - padR - tw, L.y, tw, 16); g.strokeStyle = L.col; g.lineWidth = 1; g.strokeRect(W - padR - tw + 0.5, L.y + 0.5, tw - 1, 15);
    g.fillStyle = L.col; g.textAlign = 'right'; g.textBaseline = 'middle'; g.fillText(L.s, W - padR - 5, L.y + 8.5);
  } };
  let lastC = null;
  if (B) {
    const upto = Math.min(n - 1, Math.floor(p)), frac = p - Math.floor(p);
    const bw = Math.max(1, Math.min(10, cw * 0.62));
    for (let i = 0; i <= upto; i++) {
      const b = B[i]; let o = b[1], hh = b[2], ll = b[3], c = b[4];
      if (i === upto && frac < 0.999 && !mini && i === Math.floor(p)) {            // the playhead bar grows from its open
        const f = Math.max(0.15, frac); c = o + (c - o) * f; hh = Math.max(o, c, o + (hh - o) * f); ll = Math.min(o, c, o + (ll - o) * f);
      }
      const col = c >= o ? COL.up : COL.dn, xx = x(i);
      g.strokeStyle = col; g.lineWidth = 1; g.beginPath(); g.moveTo(Math.round(xx) + 0.5, y(hh)); g.lineTo(Math.round(xx) + 0.5, y(ll)); g.stroke();
      g.fillStyle = col; const top = y(Math.max(o, c)); g.fillRect(xx - bw / 2, top, bw, Math.max(1, y(Math.min(o, c)) - top));
      lastC = c;
    }
    const dot = (i, v, col) => { if (i > upto) return; g.save(); g.shadowColor = col; g.shadowBlur = mini ? 6 : 14; g.fillStyle = col; g.beginPath(); g.arc(x(i), y(v), mini ? 2.6 : 5, 0, Math.PI * 2); g.fill(); g.restore(); };
    dot(F.entryI, t.entry, COL.gold);
    if (!t.open && num(t.exit) !== null) dot(F.exitI, t.exit, Math.round(t.usd || 0) >= 0 ? COL.up : COL.red);
    if (!mini) { g.strokeStyle = 'rgba(241,193,75,.55)'; g.lineWidth = 1; const xx = Math.round(x(Math.min(n - 1, p))) + 0.5; g.beginPath(); g.moveTo(xx, padT); g.lineTo(xx, H - padB); g.stroke(); }
  } else {
    // the sketch: a glowing path from entry to exit, clearly tagged
    const P = sketchPath(t), ww = W - padL - padR, end = Math.max(0, Math.min(1, p));
    g.save(); g.strokeStyle = COL.vio; g.shadowColor = COL.vio; g.shadowBlur = mini ? 6 : 12; g.lineWidth = mini ? 1.6 : 2.4; g.setLineDash([5, 4]); g.beginPath();
    let last = P[0];
    g.moveTo(padL + P[0][0] * ww, y(P[0][1]));
    for (let k = 1; k < P.length; k++) {
      const [f0, v0] = P[k - 1], [f1, v1] = P[k];
      if (f0 >= end) break;
      const f = Math.min(1, (end - f0) / (f1 - f0)), vv = v0 + (v1 - v0) * f;
      g.lineTo(padL + (f0 + (f1 - f0) * f) * ww, y(vv)); last = [f0 + (f1 - f0) * f, vv];
    }
    g.stroke(); g.restore(); lastC = last[1];
    g.fillStyle = COL.gold; g.beginPath(); g.arc(padL + 0.12 * ww, y(t.entry), mini ? 2.6 : 5, 0, Math.PI * 2); g.fill();
    if (end >= 1 && num(t.exit) !== null) { g.fillStyle = Math.round(t.usd || 0) >= 0 ? COL.up : COL.red; g.beginPath(); g.arc(padL + ww, y(t.exit), mini ? 2.6 : 5, 0, Math.PI * 2); g.fill(); }
    if (mini) { g.fillStyle = 'rgba(241,193,75,.9)'; g.font = '800 9px system-ui, sans-serif'; g.textAlign = 'left'; g.textBaseline = 'top'; g.fillText('SKETCH', padL + 2, 2); }
  }
  drawTags();
  return lastC;
}

/* =========================================================================================== icons + tilt */
const ICONS = { play: 'M8 5v14l11-7z', pause: 'M7 5h4v14H7zM13 5h4v14h-4z', close: 'M6 6l12 12M18 6L6 18', share: 'M12 3v12M7 8l5-5 5 5M5 13v6h14v-6',
  info: 'M12 8h.01M11 12h1v5h1M12 3a9 9 0 100 18 9 9 0 000-18z', chev: 'M9 6l6 6-6 6', back: 'M15 6l-6 6 6 6', search: 'M11 4a7 7 0 100 14 7 7 0 000-14zM20 20l-4-4',
  up: 'M12 5l7 12H5z', dn: 'M12 19L5 7h14z' };
const DSI = { chev: 'forward', back: 'back', up: 'trendUp', dn: 'trendDown' };
function icon(n) {
  const I = typeof window !== 'undefined' && window.NQX && window.NQX.icons;     // x-design v6's one icon set when loaded
  if (I && I.get) { try { const sv = I.get(DSI[n] || n, { size: n === 'up' || n === 'dn' ? 12 : 20 }); if (sv) { sv.classList.add('xj-i', `xj-ds-${n}`);   /* not xj-i-<n>: the set's pause / play are strokes, our fill rule would blank them */ sv.setAttribute('aria-hidden', 'true'); return sv; } } catch (_) { /* mine below */ } }
  const NS = 'http://www.w3.org/2000/svg', sv = document.createElementNS(NS, 'svg'), pa = document.createElementNS(NS, 'path');
  sv.setAttribute('viewBox', '0 0 24 24'); sv.setAttribute('class', `xj-i xj-i-${n}`); sv.setAttribute('aria-hidden', 'true'); pa.setAttribute('d', ICONS[n] || ''); sv.appendChild(pa); return sv;
}
const TILT = !REDUCE && (() => { try { return matchMedia('(hover: hover) and (pointer: fine)').matches; } catch (_) { return false; } })();
function tilt(a) {
  a.addEventListener('pointermove', (e) => { const r = a.getBoundingClientRect(); const x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5; a.style.setProperty('--rx', `${(-y * 5).toFixed(2)}deg`); a.style.setProperty('--ry', `${(x * 6).toFixed(2)}deg`); });
  a.addEventListener('pointerleave', () => { a.style.setProperty('--rx', '0deg'); a.style.setProperty('--ry', '0deg'); });
}

/* =========================================================================================== notes (this phone only) */
function notesAll() { try { const v = JSON.parse(localStorage.getItem(NOTE_KEY) || '{}'); return v && typeof v === 'object' ? v : {}; } catch (_) { return {}; } }
function noteGet(id) { const v = notesAll()[id]; return typeof v === 'string' ? v : ''; }
function noteSet(id, text) {
  try { const all = notesAll(); const s = String(text || '').slice(0, 2000); if (s.trim()) all[id] = s; else delete all[id]; localStorage.setItem(NOTE_KEY, JSON.stringify(all)); return true; } catch (_) { return false; }
}

/* =========================================================================================== the journal */
function mount(el, ctx) {
  const c = ctx || {};
  let demo = !!c.demo;
  try { if (!demo && /[?&]demo=1\b/.test(location.search)) demo = true; } catch (_) { /* file */ }
  const S = { el, demo, base: new URL(c.base || './', (typeof location !== 'undefined' && location.href) || import.meta.url).href, all: [], view: [],
    candles: c.feed && Array.isArray(c.feed.candles) ? c.feed.candles : null, f: { acct: 'all', bot: 'all', res: 'all', month: 'all', q: '' }, meta: null, replayIdx: null, R: null, ready: false, shown: 30 };
  if (!c.base) S.base = new URL('./', import.meta.url).href;
  clear(el); el.classList.add('xj', 'x-root');
  const DS = window.NQX && window.NQX.design;   // the v5 design system (lane design) when the page loaded it: age chip + empty state
  // the VIX close the bots sized their day on (brief.json, dated): fetched once, lazily (the replay / tunnel card); never on DEMO
  let vixP = null;
  const loadVix = () => vixP || (vixP = S.demo ? Promise.resolve(S.vix = null) : Promise.all([getJSON(new URL('ports.json', S.base).href), getJSON(new URL('brief.json', S.base).href)]).then(([po, br]) => {
    const m = new Map();   // date -> the VIX close (ports.json: 30 days, [date, vix9d, vix, vix3m]; brief.json: the newest close)
    for (const r of (po && po.vol && Array.isArray(po.vol.vix_hist) ? po.vol.vix_hist : [])) if (Array.isArray(r) && num(r[2]) !== null) m.set(String(r[0]), +r[2]);
    const b = br && br.market && br.market.vix; if (b && b.date && num(b.value) !== null) m.set(String(b.date), +b.value);
    S.vix = [...m].filter(([d]) => /^\d{4}-\d{2}-\d{2}$/.test(d)).sort((x, y) => (x[0] < y[0] ? -1 : 1)); }));
  const liveMS = () => { const f = c.feed || {}, L = f.lite || {}, X = window.X; return (typeof L.model_state === 'string' && L.model_state) || (typeof f.model_state === 'string' && f.model_state) || (X && X.live && typeof X.live.model_state === 'string' ? X.live.model_state : ''); };
  // ------------------------------------------------ the frame (skeleton first: never blank). v6: hero number, a timeline strip, one filter row
  const head = h('header', 'xj-head');
  const badge = h('span', 'xj-badge', demo ? 'DEMO' : 'REAL'); badge.classList.add(demo ? 'demo' : 'real');
  // no title of our own: the page's section header already says Journal (ctx.title: true adds one, e.g. the lab)
  const tt = h('div', 'xj-title'); if (c.title) tt.appendChild(h('span', 'xj-kicker', 'JOURNAL'));
  const chipBox = h('span', 'xj-chipbox'); chipBox.appendChild(badge); tt.appendChild(chipBox); head.appendChild(tt);
  // v7: ONE mono SRC line; the per-source ages + the why sit behind (i) (critic r1: no wall of source text)
  const srcB = h('button', 'xj-chip xj-ico xj-srci'); srcB.type = 'button'; srcB.setAttribute('aria-label', 'Sources and their ages'); srcB.setAttribute('aria-expanded', 'false'); srcB.appendChild(icon('info')); tt.insertBefore(srcB, chipBox);
  const srcd = h('div', 'xj-srcd'); srcd.hidden = true;
  srcB.addEventListener('click', () => { srcd.hidden = !srcd.hidden; srcB.setAttribute('aria-expanded', String(!srcd.hidden)); });
  const hero = h('div', 'xj-hero'); const heroV = h('b', 'xj-herov', '…'); const heroR = h('span', 'xj-heror', ' '); const heroK = h('small', 'xj-herok', 'net of the trades listed');
  hero.appendChild(heroV); hero.appendChild(heroR); hero.appendChild(heroK); head.appendChild(hero);
  const cov = h('p', 'xj-cov', ' '); head.appendChild(cov);
  srcd.appendChild(h('p', 'xj-whyn', 'Bot trades from upload, weekly review, PC feed'));
  const srcl = h('p', 'xj-srcl', ' '); srcd.appendChild(srcl); head.appendChild(srcd);   // each source with its own age (a stale one is said here, not on the hero)
  const sum = h('div', 'xj-sum'); head.appendChild(sum);
  for (const k of ['Win rate', 'PF', 'Avg R']) { const d = h('div', 'xj-stat x-tile'); d.appendChild(h('small', 'x-tile__k', k)); d.appendChild(h('b', 'x-tile__v x-num', '…')); sum.appendChild(d); }
  const tl = h('div', 'xj-tl'); tl.setAttribute('role', 'group'); tl.setAttribute('aria-label', 'Timeline: tap a month'); head.appendChild(tl);
  const foot0 = h('div', 'xj-hfoot');
  const rec = h('a', 'xj-rec', 'Full record'); rec.href = c.recordHref || 'pnl.html'; rec.appendChild(icon('chev')); foot0.appendChild(rec);
  head.appendChild(foot0);
  el.appendChild(head);
  // v7 holo: the head is a z3 holo panel (edge light, HUD brackets, scan line) with a mono micro row of its REAL sources (x-design v7 when loaded)
  const holo = (node, o) => { try { if (DS && DS.holo) DS.holo(node, o); } catch (_) { /* v6 look */ } };
  const micro = h('small', 'x-micro xj-micro', demo ? 'SRC demo fixture' : 'SRC upload · review · feed'); head.insertBefore(micro, head.firstChild);
  holo(head, { z: 3 });
  // v7: the time tunnel (x-journal-tunnel.js, lazy after the first render); its height is held from the start (no layout jump)
  const tunHost = h('div', 'xj-tunhost'); if (c.tunnel !== false) el.appendChild(tunHost);
  const bar = h('div', 'xj-filters');
  const chips = h('div', 'xj-row'); chips.setAttribute('role', 'group'); chips.setAttribute('aria-label', 'Filters'); bar.appendChild(chips);
  const sBtn = h('button', 'xj-chip xj-ico'); sBtn.type = 'button'; sBtn.setAttribute('aria-label', 'Search'); sBtn.appendChild(icon('search')); chips.appendChild(sBtn);
  const search = h('input', 'xj-search'); search.type = 'search'; search.placeholder = 'Date, account, MACD, stop…'; search.setAttribute('aria-label', 'Search the trades'); search.hidden = true;
  bar.appendChild(search);
  sBtn.addEventListener('click', () => { search.hidden = !search.hidden; sBtn.setAttribute('aria-pressed', String(!search.hidden)); if (!search.hidden) search.focus(); });
  el.appendChild(bar);
  const list = h('div', 'xj-list'); list.setAttribute('role', 'list'); el.appendChild(list);
  for (let i = 0; i < 3; i++) list.appendChild(h('div', 'xj-card xj-skel'));
  const more = h('button', 'xj-more', 'Show more'); more.type = 'button'; more.hidden = true; el.appendChild(more);
  more.addEventListener('click', () => { S.shown += 30; render(); });
  let qT = 0;
  search.addEventListener('input', () => { clearTimeout(qT); qT = setTimeout(() => { S.f.q = search.value.trim().toLowerCase(); S.shown = 30; render(); }, 120); });

  // ------------------------------------------------ filters: one row (result · bot · account); the month comes from the timeline
  function chip(key, v, txt) {
    const b = h('button', 'xj-chip', txt); b.type = 'button'; b.dataset.k = key; b.dataset.v = v; b.setAttribute('aria-pressed', String(S.f[key] === v));
    b.addEventListener('click', () => { S.f[key] = S.f[key] === v && v !== 'all' ? 'all' : v; S.shown = 30; syncChips(); render(); });
    return b;
  }
  function syncChips() { for (const x of el.querySelectorAll('.xj-chip[data-k]')) x.setAttribute('aria-pressed', String(S.f[x.dataset.k] === x.dataset.v)); }
  function drawChips() {
    for (const x of [...chips.querySelectorAll('.xj-chip[data-k], .xj-sep')]) x.remove();
    const add = (n) => chips.appendChild(n), sep = () => add(h('span', 'xj-sep'));
    add(chip('res', 'all', 'All')); add(chip('res', 'win', 'Wins')); add(chip('res', 'loss', 'Losses')); add(chip('res', 'flat', 'Breakeven'));
    sep(); add(chip('bot', 'LIT', 'LIT')); add(chip('bot', 'ATLAS', 'ATLAS'));
    sep(); for (const a of [...new Set(S.all.map((t) => t.acct))].sort()) add(chip('acct', a, a));
    drawTimeline();
  }
  drawChips();
  const pass = (t) => (S.f.acct === 'all' || t.acct === S.f.acct) && (S.f.bot === 'all' || t.bot === S.f.bot) && (S.f.res === 'all' || t.res === S.f.res)
    && (S.f.month === 'all' || t.month === S.f.month) && (!S.f.q || S.f.q.split(/\s+/).every((w) => t.hay.includes(w) || noteGet(t.id).toLowerCase().includes(w)));

  // ------------------------------------------------ the timeline strip: one bar a day (its $), the gap hatched, months to tap
  function drawTimeline() {
    clear(tl);
    const days = S.all.map((t) => t.etDay).filter(Boolean).sort();
    if (!days.length) { tl.appendChild(h('div', 'xj-tlbars')); return; }
    const byDay = {}; for (const t of S.all) if (!t.open) byDay[t.etDay] = (byDay[t.etDay] || 0) + (t.usd || 0);
    const all = []; for (let d = days[0]; d <= days[days.length - 1]; d = addDays(d, 1)) all.push(d);
    const mx = Math.max(1, ...Object.values(byDay).map(Math.abs));
    const bars = h('div', 'xj-tlbars'); bars.setAttribute('aria-hidden', 'true');
    for (const d of all) {
      const v = byDay[d], gap = S.gap && d >= S.gap.from && d <= S.gap.to;
      const col = h('i', `xj-tld${gap ? ' gap' : v === undefined ? ' none' : v > 0.5 ? ' up' : v < -0.5 ? ' dn' : ' flat'}`);
      if (v !== undefined) col.style.height = `${Math.max(10, Math.round(Math.abs(v) / mx * 100))}%`;
      col.title = `${d}${v !== undefined ? ' ' + money(v) : gap ? ' no record' : ''}`;
      bars.appendChild(col);
    }
    tl.appendChild(bars);
    const ms = h('div', 'xj-tlm');
    const months = [...new Set(all.map(monthKey))];
    for (const m of months) {
      const n = all.filter((d) => monthKey(d) === m).length;
      const b = h('button', 'xj-tlbtn', monthName(m).replace(/ \d{4}$/, '')); b.type = 'button'; b.dataset.k = 'month'; b.dataset.v = m; b.style.flexGrow = String(n);
      if (S.gap && gapMonths().includes(m)) b.appendChild(h('em', 'xj-part', 'partial'));
      b.setAttribute('aria-pressed', String(S.f.month === m));
      b.addEventListener('click', () => { S.f.month = S.f.month === m ? 'all' : m; S.shown = 30; for (const x of ms.children) x.setAttribute('aria-pressed', String(S.f.month === x.dataset.v)); render(); });
      ms.appendChild(b);
    }
    tl.appendChild(ms);
  }

  // ------------------------------------------------ the hero + 3 stats (of the trades in view)
  function drawSum() {
    const V = S.view.filter((t) => !t.open), net = V.reduce((s, t) => s + (t.usd || 0), 0), w = V.filter((t) => t.res === 'win'), l = V.filter((t) => t.res === 'loss');
    const gw = w.reduce((s, t) => s + t.usd, 0), gl = -l.reduce((s, t) => s + t.usd, 0), rs = V.map((t) => t.r).filter((v) => num(v) !== null);
    const hv = V.length ? money(net) : '—'; heroV.className = `xj-herov x-num ${tone(net)}`;
    if (heroV.textContent !== hv) { if (DS && DS.decode && V.length) { try { DS.decode(heroV, hv); } catch (_) { heroV.textContent = hv; } } else heroV.textContent = hv; }   // numbers decode in (v7)
    heroR.textContent = rs.length ? rtxt(rs.reduce((s, v) => s + v, 0)) : ' ';
    heroK.textContent = `net of ${V.length} trade${V.length === 1 ? '' : 's'} listed`;
    const vals = [[V.length ? `${Math.round(w.length / V.length * 100)}%` : '—', ''], [gl > 0 ? (gw / gl).toFixed(2) : gw > 0 ? '∞' : '—', gl > 0 && gw / gl >= 1 ? 'pos' : gl > 0 ? 'neg' : ''],
      [rs.length ? rtxt(rs.reduce((s, v) => s + v, 0) / rs.length) : '—', '']];
    [...sum.querySelectorAll('.xj-stat b')].forEach((b, i) => { b.textContent = vals[i][0]; b.className = `x-tile__v x-num ${vals[i][1]}`; });
  }

  // ------------------------------------------------ cards: glass, a CSS 3D flip (front: $ R chart; back: why, rule, time)
  let io = null;
  try { io = typeof IntersectionObserver === 'function' ? new IntersectionObserver((es) => { for (const e of es) if (e.isIntersecting) { io.unobserve(e.target); idle(() => thumb(e.target)); } }, { rootMargin: '300px' }) : null; } catch (_) { io = null; }
  function thumb(cv) {
    const t = S.byId[cv.dataset.id]; if (!t) return;
    const go = (bars) => { const F = num(t.entry) !== null ? frameOf(t, bars) : null; cv.dataset.kind = F ? 'bars' : num(t.entry) === null ? 'none' : 'sketch'; drawTrade(cv, t, F, F ? F.bars.length - 1 : 1, true); const card0 = cv.closest('.xj-card'); if (card0) fillWhy(card0, t); };
    if (t.bars) return go(t.bars);
    dayData(S, t.day).then((d) => { if (d && !t.steps) t.steps = stepsFor(t, d.events); go(d && d.bars); });
  }
  /** the back face's first line: why it entered (the bot's own logged step, else what is known) */
  const whyLine = (t) => { const sw = t.sweep || sweepOf(t.steps); if (sw) return `Swept ${sw.split(',').slice(0, 2).join(',')}`; return t.bot === 'ATLAS' ? `ATLAS ${t.member || ''} signal`.trim() : 'LIT setup'; };
  function fillWhy(a, t) { const w = a.querySelector('.xj-why'); if (w) w.textContent = whyLine(t); }
  function btn(cls, ico, label, fn) { const b = h('button', cls); b.type = 'button'; b.setAttribute('aria-label', label); b.appendChild(icon(ico)); b.addEventListener('click', (e) => { e.stopPropagation(); fn(); }); return b; }
  function card(t) {
    const a = h('article', `xj-card ${t.res}`); a.setAttribute('role', 'listitem'); a.dataset.id = t.id;
    const fl = h('div', 'xj-flip'); a.appendChild(fl);
    // front
    const fr = h('div', 'xj-face xj-front'); fr.tabIndex = 0; fr.setAttribute('role', 'button');
    const hudSpan = () => { const x = h('span', 'x-hud'); x.setAttribute('aria-hidden', 'true'); return x; };   // v7 corner brackets (absolute; safe on a flipped face)
    fr.appendChild(hudSpan());
    fr.setAttribute('aria-label', `${t.wd} ${t.etDay} ${t.hm} ET, ${t.acct}, ${t.bot} ${t.side}, ${t.open ? 'open' : money(t.usd)}. Tap for why.`);
    const top = h('div', 'xj-ctop');
    const when = h('div', 'xj-when'); when.appendChild(h('b', '', `${t.wd} ${shortDay(t.etDay)}`)); when.appendChild(h('span', '', `${t.hm} ET`)); top.appendChild(when);
    const pl = h('div', `xj-pl ${tone(t.usd)}`); pl.appendChild(h('b', '', t.open ? 'OPEN' : money(t.usd))); pl.appendChild(h('small', '', t.open ? '' : rtxt(t.r))); top.appendChild(pl);
    fr.appendChild(top);
    const tags = h('div', 'xj-tags');
    tags.appendChild(h('span', 'xj-tag acct', t.acct));
    tags.appendChild(h('span', `xj-tag bot ${t.bot.toLowerCase()}`, t.bot === 'ATLAS' ? `ATLAS${t.member ? ' ' + t.member : ''}` : 'LIT'));
    const sd = h('span', `xj-tag side ${t.side}`); sd.appendChild(icon(t.side === 'long' ? 'up' : 'dn')); sd.appendChild(document.createTextNode(t.side === 'long' ? 'Long' : 'Short')); tags.appendChild(sd);
    if (noteGet(t.id)) tags.appendChild(h('span', 'xj-tag xj-hasnote', 'note'));
    fr.appendChild(tags);
    const th = h('div', 'xj-thumb'); const cv = h('canvas'); cv.dataset.id = t.id; cv.setAttribute('aria-hidden', 'true'); th.appendChild(cv); fr.appendChild(th);
    // back
    const bk = h('div', 'xj-face xj-back'); bk.setAttribute('aria-hidden', 'true');
    bk.appendChild(hudSpan());
    bk.appendChild(h('b', 'xj-why', whyLine(t)));
    const lv = h('dl', 'xj-lv');
    const kv = (k, v, cls) => { const d = h('div', cls || ''); d.appendChild(h('dt', '', k)); d.appendChild(h('dd', '', v)); lv.appendChild(d); };
    kv('Closed by', t.open ? '—' : C.whyTxt(t.why) + (t.whyEst ? '*' : '')); kv('In trade', t.open ? '—' : dur(t.xt - t.t));
    kv('Entry', px(t.entry), 'e'); kv('Exit', t.open ? 'open' : `${t.exitEst ? '~' : ''}${px(t.exit)}`, 'x'); kv('Stop', px(t.stop), 's'); kv('Size', t.qty ? `${t.qty} MNQ` : '—');
    bk.appendChild(lv);
    bk.appendChild(h('small', 'xj-srcd', t.src === 'demo' ? 'DEMO fixture' : t.src === 'feed' ? `PC feed ${t.srcDay}` : t.src === 'review' ? `weekly review ${t.srcDay}` : `upload to ${t.srcDay}`));
    fl.appendChild(fr); fl.appendChild(bk);
    // actions (outside the flip: always tappable)
    const act = h('div', 'xj-act');
    const flipB = btn('xj-chip xj-ico xj-flipb', 'info', 'Why: flip the card', () => flip());
    act.appendChild(flipB); act.appendChild(btn('xj-chip xj-play', 'play', 'Replay this trade', () => openReplay(t.id)));
    a.appendChild(act);
    const flip = () => { const on = !a.classList.contains('is-flipped'); a.classList.toggle('is-flipped', on); fr.setAttribute('aria-hidden', String(on)); bk.setAttribute('aria-hidden', String(!on)); flipB.setAttribute('aria-pressed', String(on)); };
    a.addEventListener('click', () => flip());
    fr.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); flip(); } });
    if (TILT) tilt(a);
    if (io) io.observe(cv); else setTimeout(() => thumb(cv), 0);
    return a;
  }
  function render() {
    S.view = S.all.filter(pass);
    drawSum();
    if (S.tun) S.tun.set(S.view, S.gap);
    clear(list);
    if (!S.all.length) {
      const msg = S.demo ? 'No fixture trades.' : 'No real bot trade in the uploads or feed yet.';
      let e = null; try { e = DS && DS.empty ? DS.empty({ title: 'No trades yet', text: msg }) : null; } catch (_) { e = null; }
      list.appendChild(e || h('p', 'xj-none', msg)); more.hidden = true; return;
    }
    if (!S.view.length) { list.appendChild(h('p', 'xj-none', 'No trade matches.')); more.hidden = true; return; }
    // the rows as thunks: the first 10 now, the rest in idle chunks of 6 (no task > 120 ms on a slow phone); a newer render cancels the old one
    const tok = S.rtok = (S.rtok || 0) + 1, jobs = [];
    let lastM = '', gapDone = !S.gap || (S.f.month !== 'all' && !gapMonths().includes(S.f.month));
    const gapRow = () => { gapDone = true; jobs.push(() => { const g = h('div', 'xj-gap'); g.setAttribute('role', 'listitem'); g.appendChild(h('b', '', S.gap.text)); if (S.gap.sub) g.appendChild(h('small', '', S.gap.sub)); return g; }); };
    for (const t of S.view.slice(0, S.shown)) {
      if (!gapDone && t.etDay < S.gap.from) gapRow();
      if (t.month !== lastM) { lastM = t.month; const mm = S.view.filter((x) => x.month === t.month && !x.open), net = mm.reduce((s, x) => s + (x.usd || 0), 0);
        const part = S.gap && gapMonths().includes(t.month), m0 = t.month;
        jobs.push(() => { const sep = h('div', 'xj-month'); const nm = h('span', '', monthName(m0)); if (part) nm.appendChild(h('em', 'xj-part', 'partial'));
          sep.appendChild(nm); sep.appendChild(h('b', tone(net), `${money(net)} · ${mm.length} listed`)); return sep; }); }
      jobs.push(() => card(t));
    }
    if (!gapDone && S.view.length <= S.shown) gapRow();
    more.hidden = true;
    const run = (n) => { const f = document.createDocumentFragment(); for (let k = 0; k < n && jobs.length; k++) f.appendChild(jobs.shift()()); list.appendChild(f); };
    run(10);
    const rest = () => { if (S.rtok !== tok) return; run(6); if (jobs.length) idle(rest); else more.hidden = S.view.length <= S.shown; };
    if (jobs.length) idle(rest); else more.hidden = S.view.length <= S.shown;
  }

  // ------------------------------------------------ the full-screen replay
  function openReplay(id) {
    const t = S.byId[id]; if (!t) return;
    closeReplay();
    const R = S.R = { t, F: null, p: 0, n: 1, playing: false, speed: 2, last: 0, raf: 0, frames: 0, prevFocus: document.activeElement };
    const ov = h('div', 'xj-ov'); ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true'); ov.setAttribute('aria-label', `Replay: ${t.bot} ${t.side} ${t.etDay}`);
    R.ov = ov;
    const top = h('div', 'xj-ovtop');
    const x = btn('xj-x', 'close', 'Close the replay', closeReplay);
    const ttl = h('div', 'xj-ovt'); ttl.appendChild(h('b', '', `${t.bot === 'ATLAS' ? `ATLAS${t.member ? ' ' + t.member : ''}` : 'LIT'} ${t.side}`));
    ttl.appendChild(h('span', '', `${t.wd} ${shortDay(t.etDay)} · ${t.hm} ET · ${t.acct}`));
    const shareB = btn('xj-x xj-share', 'share', 'Share this trade', () => share(t));
    top.appendChild(ttl); top.appendChild(shareB); top.appendChild(x); ov.appendChild(top);
    R.shareMsg = h('small', 'xj-nm xj-smsg', ''); R.shareMsg.setAttribute('aria-live', 'polite'); ov.appendChild(R.shareMsg);
    // the stage: the chart on a tilted glass plane (CSS 3D), the HUD floating above it
    const stage = h('div', 'xj-stage'); const plane = h('div', 'xj-plane'); const cv = h('canvas'); cv.setAttribute('role', 'img'); plane.appendChild(cv); stage.appendChild(plane);
    const hud = h('div', 'xj-hud'); R.hudClock = h('b', '', '--:-- ET'); R.hudPl = h('span', '', ''); hud.appendChild(R.hudClock); hud.appendChild(R.hudPl); stage.appendChild(hud);
    R.kind = h('span', 'xj-kind', '…'); stage.appendChild(R.kind);
    ov.appendChild(stage); R.cv = cv; R.stage = stage; R.plane = plane;
    R.cap = h('p', 'xj-cap'); R.cap.setAttribute('aria-live', 'polite'); ov.appendChild(R.cap);
    const ctl = h('div', 'xj-ctl');
    R.btn = btn('xj-pbtn', 'play', 'Play', () => (R.playing ? pause() : play()));
    ctl.appendChild(R.btn);
    R.scrub = h('input', 'xj-scrub'); R.scrub.type = 'range'; R.scrub.min = '0'; R.scrub.max = '1000'; R.scrub.value = '0'; R.scrub.setAttribute('aria-label', 'Scrub through the trade');
    R.scrub.addEventListener('input', () => { pause(); R.goal = (+R.scrub.value / 1000) * (R.n - 1); glide(); });
    ctl.appendChild(R.scrub);
    ov.appendChild(ctl);
    const ctl2 = h('div', 'xj-ctl');
    const sp = h('div', 'xj-speed'); sp.setAttribute('role', 'group'); sp.setAttribute('aria-label', 'Speed');
    for (const v of [1, 2, 4, 8]) { const b = h('button', 'xj-chip', `${v}x`); b.type = 'button'; b.dataset.v = String(v); b.setAttribute('aria-pressed', String(v === R.speed));
      b.addEventListener('click', () => { R.speed = v; for (const y of sp.querySelectorAll('button')) y.setAttribute('aria-pressed', String(+y.dataset.v === v)); }); sp.appendChild(b); }
    ctl2.appendChild(sp);
    const nav = h('div', 'xj-nav');
    const idx = S.view.findIndex((z) => z.id === t.id);
    const prevB = btn('xj-chip xj-ico', 'back', 'Newer trade', () => openReplay(S.view[idx - 1].id)); prevB.disabled = idx <= 0;
    const nextB = btn('xj-chip xj-ico', 'chev', 'Older trade', () => openReplay(S.view[idx + 1].id)); nextB.disabled = idx < 0 || idx >= S.view.length - 1;
    nav.appendChild(prevB); nav.appendChild(nextB); ctl2.appendChild(nav);
    ov.appendChild(ctl2);
    // three facts, the prices behind a tap
    const facts = h('div', 'xj-facts');
    const fact = (k, v, cls) => { const d = h('div', `xj-fact ${cls || ''}`); d.appendChild(h('small', '', k)); d.appendChild(h('b', '', v)); facts.appendChild(d); };
    fact('Result', t.open ? 'open' : money(t.usd), tone(t.usd)); fact('R', t.open ? '—' : rtxt(t.r), tone(t.usd)); fact('Rule', t.open ? '—' : C.whyTxt(t.why) + (t.whyEst ? '*' : '')); fact('Time', t.open ? '—' : dur(t.xt - t.t));
    ov.appendChild(facts);
    // what the bot saw at the fill: a holo card that tilts under the finger (spring), rows light up one by one
    R.saw = h('section', 'xj-saw x-holo'); R.saw.setAttribute('aria-label', 'What the bot saw'); ov.appendChild(R.saw); drawSaw(R); tilt(R.saw); if (S.vix === undefined) loadVix().then(() => { if (S.R === R && S.vix) drawSaw(R); });
    const det = h('details', 'xj-det'); det.appendChild(h('summary', '', 'Prices'));
    const grid = h('dl', 'xj-lv big');
    const kv = (k, v, cls) => { const d = h('div', cls || ''); d.appendChild(h('dt', '', k)); d.appendChild(h('dd', '', v)); grid.appendChild(d); };
    kv('Entry', px(t.entry), 'e'); kv('Stop', px(t.stop), 's'); kv('Target', px(t.target), 'tg');
    kv('Exit', t.open ? 'open' : `${t.exitEst ? '~' : ''}${px(t.exit)}${t.exitEst ? ' ~ estimate' : ''}`, 'x'); kv('Size', t.qty ? `${t.qty} MNQ` : '—'); kv('Risk', num(t.risk) !== null ? money(t.risk).replace('+', '') : '—');
    det.appendChild(grid); ov.appendChild(det);
    R.steps = h('ol', 'xj-steps'); ov.appendChild(R.steps);
    const nb = h('details', 'xj-det xj-notes'); if (noteGet(t.id)) nb.open = true;
    const nl = h('summary', 'xj-nl', 'My note'); const ta = h('textarea', 'xj-ta'); ta.id = `xjn-${t.id.replace(/[^a-z0-9]/gi, '')}`; ta.setAttribute('aria-label', 'My note on this trade');
    ta.rows = 3; ta.maxLength = 2000; ta.placeholder = 'Take it again?'; ta.value = noteGet(t.id);
    const nm = h('small', 'xj-nm', 'Saved on this phone only.');
    let nT = 0; ta.addEventListener('input', () => { clearTimeout(nT); nT = setTimeout(() => { nm.textContent = noteSet(t.id, ta.value) ? 'Saved on this phone only.' : 'This browser blocks saving: the note is lost on close.'; }, 300); });
    nb.appendChild(nl); nb.appendChild(ta); nb.appendChild(nm); ov.appendChild(nb);
    ov.appendChild(h('small', 'xj-srcd', t.src === 'demo' ? 'DEMO fixture: made-up bars' : t.src === 'feed' ? `Real · PC feed ${t.srcDay}` : t.src === 'review' ? `Real · weekly review ${t.srcDay}` : `Real · upload to ${t.srcDay}`));
    document.body.appendChild(ov);
    R.bodyOverflow = document.body.style.overflow; document.body.style.overflow = 'hidden';
    R.onKey = (e) => { if (e.key === 'Escape') closeReplay(); else if (e.key === ' ' && e.target === ov) { e.preventDefault(); R.playing ? pause() : play(); } };
    document.addEventListener('keydown', R.onKey);
    R.onResize = () => paint(); window.addEventListener('resize', R.onResize);
    x.focus();
    const ready = (bars, events) => {
      if (S.R !== R) return;
      if (events && !t.steps) t.steps = stepsFor(t, events);
      R.F = num(t.entry) !== null ? frameOf(t, bars) : null;
      drawSaw(R);   // the bot's step log is in now: model state + the swept level's name
      mount3d(R);
      R.n = R.F ? R.F.bars.length : 60;
      R.kind.textContent = R.F ? '5-min bars' : 'SKETCH · no bars: entry → exit only';
      R.kind.className = `xj-kind ${R.F ? 'bars' : 'sketch'}`;
      clear(R.steps);
      for (const s of t.steps || []) { const li = h('li'); li.dataset.t = String(s.t); li.appendChild(h('b', '', (et(s.t) || {}).hm || '')); li.appendChild(document.createTextNode(s.text)); R.steps.appendChild(li); }
      R.steps.hidden = !(t.steps && t.steps.length);
      if (REDUCE) { R.p = R.n - 1; paint(); } else { R.p = 0; paint(); play(); }
    };
    if (t.bars) ready(t.bars, null); else dayData(S, t.day).then((d) => ready(d && d.bars, d && d.events));
  }
  function drawSaw(R) {
    const t = R.t, box = R.saw; clear(box);
    const hd = h('div', 'xj-sawh'); hd.appendChild(h('b', '', 'WHAT THE BOT SAW')); hd.appendChild(h('small', `xj-sawage${t.src === 'demo' ? ' demo' : ''}`, sawAge(t))); box.appendChild(hd);
    const dl = h('dl', 'xj-sawg');
    botSaw(t, S.vix, liveMS()).forEach((r, i) => { const d = h('div', `xj-sawr${r.tone ? ' ' + r.tone : ''}`); d.style.setProperty('--i', String(i));
      d.appendChild(h('dt', '', r.k)); d.appendChild(h('dd', '', r.v + (r.est ? '  ≈' : ''))); dl.appendChild(d); });
    box.appendChild(dl);
  }
  /** the tilt-under-the-finger: a damped spring toward the pointer (rotateX/Y <= 7deg), back to flat on leave; off for reduced motion */
  function tilt(el) {
    if (REDUCE) return;
    let gx = 0, gy = 0, x = 0, y = 0, vx = 0, vy = 0, raf = 0;
    const step = () => { vx = (vx + (gx - x) * 0.16) * 0.72; vy = (vy + (gy - y) * 0.16) * 0.72; x += vx; y += vy;
      el.style.setProperty('--rx', `${(-y * 7).toFixed(2)}deg`); el.style.setProperty('--ry', `${(x * 7).toFixed(2)}deg`); el.style.setProperty('--gx', `${(50 + x * 40).toFixed(1)}%`);
      raf = Math.abs(gx - x) + Math.abs(gy - y) + Math.abs(vx) + Math.abs(vy) > 0.002 ? requestAnimationFrame(step) : 0; };
    const go = () => { if (!raf) raf = requestAnimationFrame(step); };
    el.addEventListener('pointermove', (e) => { const b = el.getBoundingClientRect(); gx = Math.max(-1, Math.min(1, ((e.clientX - b.left) / b.width) * 2 - 1)); gy = Math.max(-1, Math.min(1, ((e.clientY - b.top) / b.height) * 2 - 1)); go(); });
    el.addEventListener('pointerleave', () => { gx = 0; gy = 0; go(); });
  }
  /**
   * the 3D replay (x-gl, the page's ONE WebGL engine; never our own context): candles as glowing bars, entry / stop / target as see-through
   * planes into the depth, the gold close ribbon drawing on, a glow + burst at the exit. The 2D canvas stays until the first 3D frame, and
   * for good when 3D is off (reduced motion, low power, no WebGL): the poster.
   */
  function mount3d(R) {
    const G = window.NQX && window.NQX.gl;
    if (!G || typeof G.view !== 'function' || !R.F || R.v3) return;
    const box = h('div', 'xj-gl'); box.setAttribute('aria-hidden', 'true'); R.plane.appendChild(box); R.glBox = box;
    const t = R.t, B = R.F.bars, n = B.length;
    // bloom only where the GPU copy is quick (x-gl measured it): on a slow-copy device the blit already costs, the glow sprites carry the light
    let slowCopy = true; try { const st = G.stats && G.stats(); slowCopy = !st || !!st.copySlow || st.quality === 'low'; } catch (_) { /* unknown: no bloom */ }
    // the finger: drag = orbit (springs back), hover = a small parallax tilt
    const aim = { x: 0, y: 0, drag: false, px: 0, py: 0, ox: 0, oy: 0 };
    const onMove = (e) => { const b = R.stage.getBoundingClientRect(); if (!b.width) return;
      if (aim.drag) { aim.ox = Math.max(-0.7, Math.min(0.7, aim.ox + (e.clientX - aim.px) / b.width * 2.2)); aim.oy = Math.max(-0.3, Math.min(0.35, aim.oy + (e.clientY - aim.py) / b.height * 1.2)); aim.px = e.clientX; aim.py = e.clientY; }
      else if (e.pointerType === 'mouse') { aim.x = ((e.clientX - b.left) / b.width) * 2 - 1; aim.y = ((e.clientY - b.top) / b.height) * 2 - 1; } };
    const onDown = (e) => { aim.drag = true; aim.px = e.clientX; aim.py = e.clientY; };
    const onUp = () => { aim.drag = false; };
    R.stage.addEventListener('pointermove', onMove); R.stage.addEventListener('pointerdown', onDown); window.addEventListener('pointerup', onUp); window.addEventListener('pointercancel', onUp);
    R.unaim = () => { R.stage.removeEventListener('pointermove', onMove); R.stage.removeEventListener('pointerdown', onDown); window.removeEventListener('pointerup', onUp); window.removeEventListener('pointercancel', onUp); };
    try {
      R.v3 = G.view(box, (c) => {
        const T = c.THREE, Cc = c.C, W = 5.0, HH = 2.5, grp = new T.Group(); c.scene.add(grp);
        let lo = Infinity, hi = -Infinity; for (const b of B) { lo = Math.min(lo, b[3]); hi = Math.max(hi, b[2]); }
        for (const v of [t.entry, t.stop, t.exit, t.target]) if (num(v) !== null && (v !== t.target || Math.abs(v - t.entry) < (hi - lo) * 1.6)) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
        const pad = (hi - lo) * 0.06 || 1; lo -= pad; hi += pad;
        const X = (i) => -W / 2 + (i + 0.5) * W / n, Y = (v) => -HH / 2 + (v - lo) / (hi - lo) * HH, bw = Math.max(0.012, W / n * 0.62);
        const geo = new T.BoxGeometry(1, 1, 1), mk = (col) => new T.InstancedMesh(geo, new T.MeshBasicMaterial({ color: col }), n);
        const body = [mk(Cc.mint), mk(Cc.red)], wick = [mk(Cc.mint), mk(Cc.red)], idx = [[], []], m = new T.Matrix4();
        B.forEach((b, i) => { const k = b[4] >= b[1] ? 0 : 1, j = idx[k].length; idx[k].push(i);
          m.compose(new T.Vector3(X(i), (Y(b[1]) + Y(b[4])) / 2, 0), new T.Quaternion(), new T.Vector3(bw, Math.max(0.008, Math.abs(Y(b[4]) - Y(b[1]))), bw)); body[k].setMatrixAt(j, m);
          m.compose(new T.Vector3(X(i), (Y(b[2]) + Y(b[3])) / 2, 0), new T.Quaternion(), new T.Vector3(bw * 0.18, Math.max(0.008, Y(b[2]) - Y(b[3])), bw * 0.18)); wick[k].setMatrixAt(j, m); });
        for (const q of body.concat(wick)) { q.count = 0; q.frustumCulled = false; grp.add(q); }   // instance bounds are not tracked: never cull
        // the walls: entry / stop / target as holo glass (a shelf into the depth + an upright fin on the front edge) from the entry bar on;
        // a wall flashes and throws sparks the moment price touches it
        const x0 = X(R.F.entryI) - W / n / 2, span = W / 2 - x0, walls = [];
        const wall = (v, col, txt, up) => {
          if (num(v) === null) return;
          const g2 = new T.Group(); g2.position.set(x0 + span / 2, Y(v), 0); grp.add(g2);
          const shelf = c.h.holoMesh ? c.h.holoMesh(new T.BoxGeometry(span, 0.012, 1.1), { color: col, opacity: 0.16, lines: 14 }) : new T.Mesh(new T.BoxGeometry(span, 0.03, 1.3), new T.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.14, depthWrite: false }));
          shelf.position.z = -0.42; g2.add(shelf);
          const fin = new T.Mesh(new T.PlaneGeometry(span, 0.2), new T.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.06, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide }));
          fin.position.z = 0.15; g2.add(fin);
          const edge = c.h.ribbon([[-span / 2, 0, 0.16], [span / 2, 0, 0.16]], { width: 0.014, color: col, opacity: 0.95 }); g2.add(edge);
          // a dark halo keeps the label legible over the glass; ENTRY sits at the far end (the fill's candles are at the near end)
          const lab = c.h.textSprite(`${txt} ${px(v)}`, { height: 0.13, color: col, glowColor: 'rgba(0,0,0,.9)' });
          lab.position.set(txt === 'ENTRY' ? span / 2 - 0.7 : -span / 2 + 0.62, 0.11 * up, 0.42); lab.renderOrder = 5; g2.add(lab);
          walls.push({ v, col, fin, g: g2, lab, hit: false, flash: 0 });
        };
        R.walls = walls; wall(t.target, Cc.mint, 'TGT', t.dir); wall(t.stop, Cc.red, 'STOP', -t.dir); wall(t.entry, Cc.gold, 'ENTRY', t.dir);   // labels away from each other
        const zone = (a, b, col, op) => { if (num(a) === null || num(b) === null) return; const hgt = Math.abs(Y(a) - Y(b)); const z = new T.Mesh(new T.BoxGeometry(span, hgt, 0.5), new T.MeshBasicMaterial({ color: col, transparent: true, opacity: op, depthWrite: false })); z.position.set(x0 + span / 2, (Y(a) + Y(b)) / 2, -0.3); grp.add(z); };
        zone(t.entry, t.stop, Cc.red, 0.06); if (num(t.target) !== null && Math.abs(t.target - t.entry) < (hi - lo) * 1.6) zone(t.entry, t.target, Cc.mint, 0.045);
        // the sweep: LIT's swept extreme (1 tick inside the stop) as a violet line up to the entry; sparks on the bar that took it
        const lit = t.bot !== 'ATLAS', swL = lit && num(t.stop) !== null ? t.stop + t.dir * 0.25 : null;
        let swI = -1;
        if (swL !== null) {
          for (let i = R.F.entryI; i >= 0; i--) { const b = B[i]; if (t.dir === 1 ? b[3] <= swL + 0.25 : b[2] >= swL - 0.25) { swI = i; break; } }
          const sx = X(Math.max(0, swI < 0 ? 0 : swI - 3));
          grp.add(c.h.ribbon([[sx, Y(swL), 0.18], [X(R.F.entryI), Y(swL), 0.18]], { width: 0.016, color: 'violet', opacity: 0.95 }));
          const sl = c.h.textSprite('SWEEP', { height: 0.1, color: 'violet', glowColor: 'rgba(0,0,0,.9)' }); sl.renderOrder = 5; sl.position.set(sx + 0.24, Y(swL) - t.dir * 0.1, 0.2); grp.add(sl);
        }
        // the price: a gold ribbon drawing on, a bright comet head gliding between closes, a short hot light trail behind it
        const rib = c.h.ribbon(B.slice(0, 2).map((b, i) => [X(i), Y(b[4]), 0.2]), { width: 0.028, color: 'gold', opacity: 0.85 }); grp.add(rib);
        const trail = c.h.ribbon([[0, 0, 0.22], [0.01, 0, 0.22]], { width: 0.075, color: 'gold', opacity: 0.5 }); grp.add(trail);
        const head = c.h.glowSprite(Cc.gold, 0.42), core = c.h.glowSprite('white', 0.12); grp.add(head); grp.add(core);
        const ent = c.h.glowSprite(Cc.gold, 0.35); ent.position.set(X(R.F.entryI), Y(t.entry), 0.25); ent.visible = false; grp.add(ent);
        const win = Math.round(t.usd || 0) >= 0, ex = c.h.glowSprite(win ? Cc.mint : Cc.red, 0.5); ex.visible = false; grp.add(ex);
        if (num(t.exit) !== null) ex.position.set(X(R.F.exitI), Y(t.exit), 0.25);
        c.h.burst(grp, { at: [0, -40, 0], count: 1, life: 0.05 });   // warms the spark shader with the scene (no compile hitch at the first real burst)
        c.camera.position.set(0, 0.9, 5.9); c.camera.lookAt(0, 0.22, 0);
        let lastK = -1, burst = false, swept = false, clock = 0, rBest = 0, rWorst = 0, tone0 = '';
        const cam = { x: 0, vx: 0, yaw: 0, vyaw: 0, pit: 0, vpit: 0 };
        const spring = (o, k, goal, dt) => { const a = (goal - o[k]) * 60 - o['v' + k] * 11; o['v' + k] += a * dt; o[k] += o['v' + k] * dt; };   // critically-ish damped
        const closeAt = (p) => { const i = Math.max(0, Math.min(n - 1, Math.floor(p))), f = Math.min(1, p - i), a = B[i][4], b = i + 1 < n ? B[i + 1][4] : a; return [X(i) + (i + 1 < n ? f * W / n : 0), a + (b - a) * f]; };
        return {
          update(dt) {
            const RR = S.R === R ? R : null; if (!RR) return;
            dt = Math.min(0.05, dt || 0.016); clock += dt;
            const k = Math.min(n, Math.floor(RR.p) + 1);
            if (k !== lastK) {
              lastK = k;
              for (const q of [0, 1]) { let cnt = 0; while (cnt < idx[q].length && idx[q][cnt] < k) cnt++; body[q].count = cnt; wick[q].count = cnt; body[q].instanceMatrix.needsUpdate = true; wick[q].instanceMatrix.needsUpdate = true; }
              if (k >= 2) rib.setPoints(B.slice(0, k).map((b, i) => [X(i), Y(b[4]), 0.2]));
              ent.visible = k > R.F.entryI;
              if (swI >= 0 && k > swI && !swept) { swept = true; c.h.burst(grp, { at: [X(swI), Y(swL), 0.3], color: 'violet', count: 26, speed: 1.1, size: 0.1 }); }
              if (k <= swI) swept = false;
              // a wall touched by this bar (after the fill): flash + sparks where price met it
              const b = B[k - 1];
              for (const w2 of walls) { const touch = k - 1 > R.F.entryI && b[3] <= w2.v && b[2] >= w2.v;
                if (touch && !w2.hit) { w2.hit = true; w2.flash = 1; c.h.burst(grp, { at: [X(k - 1), Y(w2.v), 0.3], color: w2.col, count: 22, speed: 1.2, size: 0.1 }); }
                if (k - 1 <= R.F.entryI) w2.hit = false; }
              const out = !t.open && num(t.exit) !== null && k > R.F.exitI; ex.visible = out;
              if (out && !burst) { burst = true; c.h.burst(grp, { at: [ex.position.x, ex.position.y, 0.3], color: win ? Cc.mint : Cc.red, count: 48 }); }
              if (!out) burst = false;
            }
            // the comet: between closes, the trail = the last ~8 bars + the head, colored by the open R; +1R, +2R.. throw mint sparks
            const [hx, hp] = closeAt(RR.p), hy = Y(hp); head.position.set(hx, hy, 0.24); core.position.set(hx, hy, 0.26);
            const pulse = 1 + Math.sin(clock * 6) * 0.08; head.scale.setScalar(0.42 * pulse); ent.scale.setScalar(0.35 * (1 + Math.sin(clock * 3) * 0.12));
            const i0 = Math.max(0, Math.floor(RR.p) - 8), tp = []; for (let i = i0; i <= Math.min(n - 1, Math.floor(RR.p)); i++) tp.push([X(i), Y(B[i][4]), 0.22]); tp.push([hx, hy, 0.22]);
            if (tp.length >= 2) trail.setPoints(tp);
            const inT = RR.p >= R.F.entryI && (t.open || RR.p <= R.F.exitI + 1), r = inT && t.pts ? (hp - t.entry) * t.dir / t.pts : 0;
            const tn = !inT ? 'gold' : r >= 0 ? 'mint' : 'red'; if (tn !== tone0) { tone0 = tn; trail.setColor(tn); head.material.color = c.h.color(tn); }
            if (inT && Math.floor(r) > rBest && r >= 1) { rBest = Math.floor(r); c.h.burst(grp, { at: [hx, hy, 0.3], color: 'mint', count: 16 + rBest * 6, speed: 1, size: 0.09 }); }
            if (inT && r <= -0.5 && rWorst === 0) { rWorst = -1; c.h.burst(grp, { at: [hx, hy, 0.3], color: 'red', count: 12, speed: 0.8, size: 0.08 }); }
            if (RR.p < R.F.entryI) { rBest = 0; rWorst = 0; }
            for (const w2 of walls) { w2.flash *= Math.pow(0.04, dt); w2.fin.material.opacity = 0.06 + w2.flash * 0.5; w2.fin.scale.y = 1 + w2.flash * 0.8; }
            // the camera follows the head (spring), the finger orbits / tilts, a slow idle drift keeps it alive
            spring(cam, 'x', Math.max(-1.3, Math.min(1.3, hx * 0.5)), dt);
            spring(cam, 'yaw', aim.ox + aim.x * 0.12 + Math.sin(clock * 0.3) * 0.05 - 0.1, dt);
            spring(cam, 'pit', aim.oy + aim.y * 0.06 + 0.06, dt);
            if (!aim.drag) { aim.ox *= Math.pow(0.25, dt); aim.oy *= Math.pow(0.25, dt); }
            grp.rotation.y = cam.yaw; grp.rotation.x = cam.pit;
            c.camera.position.x = cam.x; c.camera.lookAt(cam.x * 0.85, 0.22, 0);
          },
          dispose() {},
        };
      // blit, always: the replay is a full-screen sheet ABOVE the page, so a direct view (drawn on the page-wide canvas behind
      // everything, its hosts made see-through) would show the journal through the sheet
      }, { host: R.stage, mode: 'blit', fx: slowCopy ? undefined : { bloom: 1.1, threshold: 0.45, vignette: 0.45 }, poster: () => { R.stage.classList.remove('is-3d'); R.on3d = false; return () => { if (S.R === R) { R.on3d = true; R.stage.classList.add('is-3d'); } }; } });   // undo = the 3D took over
      // switch to 3D the moment the first 3D frame lands, even when the replay is paused (paint() is not running then)
      let tries = 0; const on = setInterval(() => { tries++; if (S.R !== R || !R.v3 || tries > 60) { clearInterval(on); return; }
        if (!R.on3d && (R.v3.frames > 0 || box.classList.contains('nqgl-drawn')) && R.v3.quality !== 'off') { R.on3d = true; R.stage.classList.add('is-3d'); clearInterval(on); } }, 250);
    } catch (_) { R.v3 = null; }
  }
  /** the time at the playhead: a bar's close (bars) or a share of entry..exit (sketch) */
  function atTime(R) {
    const t = R.t;
    if (R.F) { const b = R.F.bars[Math.min(R.n - 1, Math.floor(R.p))]; return b[0] + C.TF * Math.min(1, R.p - Math.floor(R.p) + (R.p >= R.n - 1 ? 1 : 0)); }
    const f = R.p / (R.n - 1), span = Math.max(300, (t.xt || t.t + 3600) - t.t);
    return f < 0.12 ? t.t - (0.12 - f) / 0.12 * 1800 : t.t + (f - 0.12) / 0.88 * span;
  }
  function paint() {
    const R = S.R; if (!R) return;
    const t = R.t, at = atTime(R);
    // the 2D chart is hidden under the 3D: skip its redraw then (one less canvas paint in the same frame as the 3D), keep its close
    const close = R.on3d && R.F ? (() => { const B = R.F.bars, i = Math.min(B.length - 1, Math.floor(R.p)), f = R.p - Math.floor(R.p), b = B[i];
      return i === Math.floor(R.p) && f < 0.999 ? b[1] + (b[4] - b[1]) * Math.max(0.15, f) : b[4]; })() : drawTrade(R.cv, t, R.F, R.F ? R.p : R.p / (R.n - 1), false);
    if (R.v3 && !R.on3d && (R.v3.frames > 0 || (R.glBox && R.glBox.classList.contains('nqgl-drawn'))) && R.v3.quality !== 'off') { R.on3d = true; R.stage.classList.add('is-3d'); }
    R.frames++;
    if (!R.gliding) R.scrub.value = String(Math.round(R.p / Math.max(1, R.n - 1) * 1000));
    const end = R.p >= R.n - 1;
    R.hudClock.textContent = `${(et(at) || {}).hm || '--:--'} ET`;
    let pl = null, r = null;
    if (end || (t.xt && at >= t.xt)) { pl = t.usd; r = t.r; } else if (R.F && at >= t.t && num(close) !== null && t.pts) { r = (close - t.entry) * t.dir / t.pts; pl = num(t.risk) !== null ? r * t.risk : null; }
    R.hudPl.textContent = r === null ? '' : `${pl !== null ? money(pl) + ' · ' : ''}${rtxt(r)}`; R.hudPl.className = tone(pl ?? r);
    const capT = end ? null : at;
    const txt = !R.F && capT !== null && capT >= t.t && (!t.xt || capT < t.xt) ? `${caption(t, t.t, null)} (Sketch: the path between is not published.)` : caption(t, capT, close);
    if (R.cap.textContent !== txt) R.cap.textContent = txt;
    R.cv.setAttribute('aria-label', txt);
    for (const li of R.steps.querySelectorAll('li')) li.className = +li.dataset.t <= at ? 'on' : '';
  }
  /** the smooth scrub: the playhead eases to where the finger is (one rAF loop, stops when there) */
  function glide() {
    const R = S.R; if (!R || R.gliding) return;
    if (REDUCE) { R.p = R.goal; paint(); return; }
    R.gliding = true;
    const step = () => { if (S.R !== R || R.playing) { R.gliding = false; return; } const d = R.goal - R.p; R.p = Math.abs(d) < 0.02 ? R.goal : R.p + d * 0.28; paint(); if (R.p !== R.goal) requestAnimationFrame(step); else R.gliding = false; };
    requestAnimationFrame(step);
  }
  function play() {
    const R = S.R; if (!R || R.playing) return;
    if (R.p >= R.n - 1) R.p = 0;
    R.playing = true; setBtn(R, 'pause'); R.last = performance.now();
    const loop = () => {
      if (!R.playing || S.R !== R) return;
      const now = performance.now(), dt = Math.min(0.25, (now - R.last) / 1000); R.last = now;
      R.p = Math.min(R.n - 1, R.p + dt * R.speed * (R.F ? 1.5 : 6));
      paint();
      if (R.p >= R.n - 1) { pause(); return; }
      R.raf = requestAnimationFrame(loop);
    };
    R.raf = requestAnimationFrame(loop);
  }
  function setBtn(R, n) { clear(R.btn); R.btn.appendChild(icon(n)); R.btn.setAttribute('aria-label', n === 'pause' ? 'Pause' : 'Play'); }
  function pause() { const R = S.R; if (!R) return; R.playing = false; cancelAnimationFrame(R.raf); setBtn(R, 'play'); }
  function closeReplay() {
    const R = S.R; if (!R) return;
    pause(); S.R = null;
    if (R.v3) { try { R.v3.remove(); } catch (_) { /* gone */ } R.v3 = null; }
    if (R.unaim) R.unaim();
    document.removeEventListener('keydown', R.onKey); window.removeEventListener('resize', R.onResize);
    document.body.style.overflow = R.bodyOverflow || '';
    if (R.ov && R.ov.parentNode) R.ov.parentNode.removeChild(R.ov);
    render();
    const back = list.querySelector(`[data-id="${CSS && CSS.escape ? CSS.escape(R.t.id) : R.t.id}"]`) || R.prevFocus; try { if (back && back.focus) back.focus(); } catch (_) { /* gone */ }
  }

  // ------------------------------------------------ share (sharecard.js: names only, no ids)
  async function share(t) {
    const R = S.R; const msg = R ? R.shareMsg : null; const say = (s) => { if (msg) msg.textContent = s; };
    try {
      const day = await dayData(S, t.day);
      const F = frameOf(t, t.bars || (day && day.bars));
      const { cardModel, draw: drawCard } = await loadCard();
      const M = cardModel({ day: t.etDay, total: t.usd, source: t.src === 'demo' ? 'backtest' : 'live', accounts: [],
        trades: [{ name: label(t.acct), side: t.side, usd: t.usd, r: t.r, t: t.t, xt: t.xt, entry: t.entry, exit: t.exit }], bars: F ? F.bars : [] });
      const cv = document.createElement('canvas'); drawCard(cv, M, { size: 'post', style: 'prime' });
      const b = await new Promise((res) => cv.toBlob((x) => res(x), 'image/png'));
      if (!b) { say('Could not make the image on this browser.'); return; }
      const name = `olympus-nq-trade-${t.etDay}-${t.hm.replace(':', '')}.png`;
      let f = null; try { f = new File([b], name, { type: 'image/png' }); } catch (_) { f = null; }
      if (f && navigator.canShare && navigator.canShare({ files: [f] }) && navigator.share) {
        try { await navigator.share({ files: [f], title: 'OLYMPUS · NQ' }); say('Shared.'); return; } catch (e) { if (e && e.name === 'AbortError') return; }
      }
      const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = name; document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 4000);
      say(t.src === 'demo' ? 'Saved (DEMO card, stamped not live).' : 'Saved. Post it from your photos.');
    } catch (_) { say('Could not make the image.'); }
  }

  // ------------------------------------------------ load
  /** the ONE chip: REAL / DEMO + the data's age; red when stale (the feed > 1 day, or only an upload > 3 days old) */
  function setAgeChip(ts, daily, full) {
    if (!DS || !DS.age || S.demo) return false;
    try { const a = DS.age(ts, daily ? { tradingDay: true, lag: 1 } : { fresh: 120, stale: 86400 }); a.el.classList.add('xj-age'); if (full) a.el.title = full; clear(chipBox); chipBox.appendChild(a.el); return true; } catch (_) { return false; }
  }
  function setBadge(text, level, full) {
    badge.textContent = text; badge.className = `xj-badge x-age ${S.demo ? 'demo' : level === 'old' ? 'old' : 'real'}`;
    badge.setAttribute('data-age', S.demo ? 'demo' : level === 'old' ? 'stale' : level === 'live' ? 'live' : 'min');
    if (full) { badge.title = full; badge.setAttribute('aria-label', full); }
  }
  function gapMonths() { if (!S.gap) return []; const out = []; for (let m = monthKey(S.gap.from); m <= monthKey(S.gap.to); m = monthKey(addDays(`${m}-28`, 7))) out.push(m); return out; }
  function setCover(rows) {
    const days = rows.map((t) => t.etDay).filter(Boolean).sort();
    const range = days.length ? `${shortDay(days[0])} – ${shortDay(days[days.length - 1])}` : '';
    clear(cov); cov.appendChild(document.createTextNode(days.length ? range : '\u00a0'));
    if (S.gap) { cov.appendChild(document.createTextNode(' ')); cov.appendChild(h('em', 'xj-part', 'partial')); }
    cov.className = `xj-cov${S.gap ? ' partial' : ''}`;
  }
  /* v8 perf (motion r1): build only while the panel is on screen (a hidden tab keeps just the parsed json), in slices < 50 ms */
  const yieldT = () => new Promise((r) => setTimeout(r, 0));
  const onScreen = () => !document.hidden && el.isConnected && el.getClientRects().length > 0;
  let pend = null;
  const whenShown = (fn) => { if (onScreen()) { pend = null; return fn(); } pend = fn; return null; };
  const flush = () => { if (pend && onScreen()) { const f = pend; pend = null; f(); } };
  try { if (typeof IntersectionObserver === 'function') new IntersectionObserver(() => flush(), { rootMargin: '200px' }).observe(el); } catch (_) { /* old browser: nqx:tab only */ }
  addEventListener('nqx:tab', () => setTimeout(flush, 30)); document.addEventListener('visibilitychange', flush);
  async function setAll(rows, srcLine, st) {
    const gen = S.gen = (S.gen || 0) + 1, all = []; let t0 = performance.now();
    for (const t0r of rows) {
      const t = finish(t0r, st); if (t.acct && (num(t.entry) !== null || t.src === 'review')) all.push(t);   // a booked trade with no prices still counts (shown as —)
      if (performance.now() - t0 > 30) { await yieldT(); if (gen !== S.gen) return; t0 = performance.now(); }
    }
    S.all = all; S.byId = {}; for (const t of S.all) S.byId[t.id] = t;
    setCover(S.all);
    drawChips(); if (performance.now() - t0 > 20) { await yieldT(); if (gen !== S.gen) return; }
    render(); S.ready = true;
    if (c.tunnel !== false && !S.tunLoading) {
      S.tunLoading = true;
      idle(() => { loadVix(); return import('./x-journal-tunnel.js?v=2').then((m) => {
        S.tun = m.mountTunnel(tunHost, { onReplay: (id) => openReplay(id), fmt: { money, rtxt, tone, day: (t) => `${t.wd} ${shortDay(t.etDay)}`, time: (t) => t.hm,
          rule: (t) => C.whyTxt(t.why), dur: (t) => dur(t.xt - t.t), why: (t) => whyLine(t), month: (t) => monthName(t.month).toUpperCase(), saw: (t) => botSaw(t, S.vix, liveMS()), age: (t) => sawAge(t) } });
        S.tun.set(S.view, S.gap); tunHost.classList.add('is-on');
        try { if (DS && DS.parallax) DS.parallax(tunHost, 0.04); } catch (_) { /* no depth scroll */ }
      }).catch(() => { tunHost.hidden = true; }); });
    }
  }
  async function load() {
    if (S.demo) { await new Promise((r) => setTimeout(r, 0)); const D = demoTrades(); await new Promise((r) => setTimeout(r, 0)); S.gap = { from: '2026-11-02', to: '2026-11-06', text: 'No trade record Nov 2 – Nov 6', sub: 'DEMO gap (fixture)' };
      setAll(D, 'DEMO fixtures · not real trades'); setBadge('DEMO', '', 'DEMO fixtures, not real trades'); return; }
    const feedLite = c.feed && (c.feed.lite || (c.feed.at || c.feed.board ? c.feed : null));
    const tUrl = new URL('../trading/trades.json', S.base).href, F0 = c.feed || {};
    const shared = F0.trades && Array.isArray(F0.trades.trades) ? Promise.resolve(F0.trades)          // the page's own copy (one download for Perf / Ports / Journal)
      : typeof F0.json === 'function' ? Promise.resolve(F0.json(tUrl)).catch(() => null).then((d) => d || getJSON(tUrl)) : getJSON(tUrl);
    const wUrl = new URL('week_review.json', S.base).href;
    const wShared = F0.wr && Array.isArray(F0.wr.weeks) ? Promise.resolve(F0.wr) : typeof F0.json === 'function' ? Promise.resolve(F0.json(wUrl)).catch(() => null).then((d) => d || getJSON(wUrl)) : getJSON(wUrl);
    const [tj, idx, wr] = await Promise.all([shared, getJSON(new URL('replay/index.json', S.base).href), wShared]);
    await yieldT();   // the json parse and the build run in separate frames
    if (idx && Array.isArray(idx.days)) S.replayIdx = new Set(idx.days.map((d) => d.day));
    let lite = feedLite;
    if (!lite && window.NQ_FEED && window.NQ_FEED.lite) lite = window.NQ_FEED.lite;
    if (lite) await loadLive();
    const up = tj ? fromTradesJson(tj) : [], fd = lite ? fromFeed(lite, c.feed && c.feed.bars) : [], W = wr ? fromWeekReview(wr) : { rows: [], days: new Set() };
    await yieldT();
    const rows = merge(up, fd, W.rows);
    // the coverage: the daily upload's last day -> the PC feed's first trade day; a hole between them is said, never hidden
    const upTo = tj ? [tj.upto && tj.upto.live_lit, tj.upto && tj.upto.live_atlas].filter(Boolean).sort().pop() || '' : '';
    const fdDays = fd.map((t) => (et(t.t) || {}).day).filter(Boolean).sort();
    const today = (et(Date.now() / 1000) || {}).day || '';
    S.gap = null;
    // the days no source covers between the upload's end and the feed's first trade (or today without a feed); the weekly review covers its days
    const endDay = fdDays.length ? addDays(fdDays[0], -1) : today && upTo && addDays(upTo, 3) < today ? today : '';
    const holes = []; if (upTo && endDay) for (let d = addDays(upTo, 1); d <= endDay; d = addDays(d, 1)) { const wd = new Date(`${d}T12:00:00Z`).getUTCDay(); if (wd !== 0 && wd !== 6 && !W.days.has(d)) holes.push(d); }   // weekends: no CME trading day
    if (holes.length) {
      const from = holes[0], to = holes[holes.length - 1], wrTo = [...W.days].sort().pop();
      S.gap = { from, to, text: fdDays.length || to !== today ? `No trade record ${shortDay(from)}${from !== to ? ' – ' + shortDay(to) : ''}` : `No trade record since ${shortDay(from)}`,
        sub: `Upload stopped ${upTo}${wrTo ? ` · weekly review to ${wrTo}` : ''}${fdDays.length ? ` · feed from ${fdDays[0]}` : ' · no PC feed'}` };
    }
    const parts = [];
    const dayOld = (d) => (Date.now() - Date.parse(`${d}T21:00:00Z`)) / 86400000 > 3;
    const wrTo = W.days.size ? [...W.days].sort().pop() : '';
    if (tj) parts.push(`upload ${shortDay(upTo || '?')}${upTo && dayOld(upTo) ? ' (stale)' : ''}`);
    if (wr && wrTo) parts.push(`review ${shortDay(wrTo)}${dayOld(wrTo) ? ' (stale)' : ''}`);
    if (lite && num(lite.t)) parts.push(`feed ${ago(lite.t)}`);
    srcl.textContent = parts.length ? parts.join(' · ') : '\u00a0';
    const nStale = parts.filter((x) => x.includes('(stale)')).length;
    micro.textContent = `SRC ${parts.length ? parts.map((x) => x.split(' ')[0]).join(' · ') : 'none'}${nStale ? ` · ${nStale} stale` : ''}`;
    const line = rows.length ? parts.join(' · ') : (tj || lite ? 'No real trade yet' : 'Offline: try again later');
    const st = lite ? stages(lite) : {};
    whenShown(() => setAll(rows, line, st));
    const nowS = Date.now() / 1000, short = (sec) => (sec < 3600 ? `${Math.max(1, Math.round(sec / 60))} min` : sec < 172800 ? `${Math.round(sec / 3600)} h` : `${Math.round(sec / 86400)} d`);
    if (lite && num(lite.t)) { if (!setAgeChip(lite.t, false, `Real trades · ${line}`)) setBadge(`REAL · ${short(nowS - lite.t)}`, nowS - lite.t > 86400 ? 'old' : 'fresh', `Real trades · ${line}`); }
    // the hero ages its NEWEST source; a stale one is said in the sources line
    else if (upTo || wrTo) { const last = [upTo, wrTo].filter(Boolean).sort().pop(), d = (Date.parse(`${last}T21:00:00Z`) / 1000) || nowS; if (!setAgeChip(d, true, `Real trades · ${line}`)) setBadge(`REAL · to ${shortDay(last)} · ${short(nowS - d)} old`, nowS - d > 3 * 86400 ? 'old' : 'fresh', `Real trades · ${line}`); }
    else setBadge(rows.length ? 'REAL' : 'NO DATA', 'old', line);
  }
  load().catch(() => { setBadge('OFFLINE', 'old', 'Could not load the trades'); clear(list); list.appendChild(h('p', 'xj-none', 'No data right now: try again later.')); });
  /** a newer PC feed: reload in place (no remount, no layout jump) */
  const update = (feed) => { c.feed = feed; try { if (DS && DS.scan) DS.scan(head); } catch (_) { /* v6 */ } if (feed && Array.isArray(feed.candles)) { S.candles = feed.candles; DAYS.clear(); } if (!S.demo) load().catch(() => {}); };
  const api = { S, update, tunnel: () => S.tun, ready: () => S.ready, open: openReplay, close: closeReplay, play, pause, seek: (p) => { if (S.R) { S.R.p = Math.max(0, Math.min(S.R.n - 1, p)); paint(); } }, share, render };
  return api;
}

window.NQX = window.NQX || {};
window.NQX.journal = { mount, idKey, label, result, stages, stageAt, fromWeekReview, caption, botSaw, sawAge, stepsFor, fromTradesJson, fromFeed, merge, finish, demoTrades, last: null };
const _m = mount; window.NQX.journal.mount = (el, ctx) => (window.NQX.journal.last = _m(el, ctx));
