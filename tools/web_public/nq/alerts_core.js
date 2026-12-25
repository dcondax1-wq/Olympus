// ALERTS CENTER core (h7-alertlog 2026-12-02; owner: one place for every bot notice). Pure: no DOM, no network. Classic script
// (window.ALERTS_CORE) + CommonJS for node tests (tests/test_nq_alerts.py). The page (alerts.js) hands in the PC's own signed posts:
//   posts(ndjson)          -> every status post in an ntfy /json?poll=1 answer (core "le-live" + the "le-live-ext" parts' x blocks),
//                             each with its time; the page keeps only the signed lines first (PC_FEED.keepSigned), like every NQ page
//   extract(post)          -> the notices one post carries: brd.ev (the board: passes, payouts, errors, bot started, the 07:30 brief),
//                             at (every real account's trades: opened / closed with $ and R), ck.need (the ONE thing at the PC), ck.up.v
//                             (the version the PC runs: a new one = "PC updated"), nt (NinjaTrader's own $ today: a closed trade whose
//                             account NinjaTrader shows differently gets that number in the same sentence)
//   merge(old, fresh, now) -> one list, newest first, each notice once (key), at most KEEP, nothing older than 14 days
//   view(list, filter, now)-> { rows (the last 50 of the filter: time ET + one sentence), counts per chip }
// Names only, never a broker id: an account id with 5+ digits reads "an account".
(function (root) {
  'use strict';
  const KEEP = 200, SHOW = 50, MAX_AGE_S = 14 * 86400;
  const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
  const okN = (v) => typeof v === 'number' && Number.isFinite(v);
  const arr = (x) => (Array.isArray(x) ? x : []);
  const CATS = ['trades', 'money', 'problems', 'updates'];
  const KIND = {
    combo_trade: 'trades',
    eval_passed: 'money', payout_ready: 'money', payout_requested: 'money', balance: 'money', brief: 'money', daily_review: 'money', weekly_review: 'money',
    eval_failed: 'problems', account_locked: 'problems', order_rejected: 'problems', pc_silent: 'problems', risk_alert: 'problems', self_heal: 'problems', bot_stopped: 'problems',
    bot_started: 'updates', claude_note: 'updates', plan_changed: 'updates', owner_note: 'updates',
  };
  const NAMES = { mffu50k_eval: 'Zlarior 50K', lit: 'Zlarior 50K', zlarior: 'Zlarior 50K', b25k_2: 'Zlarior 25K #2', fresh25: 'Zlarior 25K #2',
    atlas: 'ATLAS 25K funded', rapid: 'Rapid EOD 25K', rapid1: 'Rapid EOD 25K', rapid2: 'Rapid EOD 25K #2', rapid3: 'Rapid EOD 25K #3', acctr: 'Rapid EOD 25K', acctr2: 'Rapid EOD 25K #2', acctr3: 'Rapid EOD 25K #3', blitz: 'BLITZ (paper)' };
  function nameOf(id) {
    const s = String(id == null ? '' : id).trim();
    if (!s) return 'The PC';
    if (NAMES[s]) return NAMES[s];
    if (/\d{5,}|MFFU/i.test(s)) return 'An account';
    return s.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()).slice(0, 28);
  }
  /** no broker id ever reaches the screen: a run of 6+ digits (or an MFFU account name) keeps its last 4 */
  const scrub = (t) => String(t == null ? '' : t).replace(/[\x00-\x1f\x7f]/g, ' ').replace(/>/g, '›').replace(/</g, '‹').replace(/\bMFFU[A-Z]*\d+/g, 'account').replace(/\d{6,}/g, (m) => '…' + m.slice(-4)).replace(/\s+/g, ' ').trim();
  const sentence = (t) => { const s = scrub(t).slice(0, 220).replace(/[\s·,;:-]+$/, ''); return !s ? '' : /[.!?]$/.test(s) ? s : s + '.'; };
  const usd = (v, sign) => { if (!okN(v)) return ''; const a = Math.round(Math.abs(v)); return (v < 0 && a ? '-' : sign && v > 0 && a ? '+' : '') + '$' + a.toLocaleString('en-US'); };
  const px = (v) => (okN(v) ? v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '');

  // ------------------------------------------------------------------------------------------------ ET clock
  function etParts(t) {
    try {
      const f = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: 'numeric', minute: '2-digit', hour12: false, weekday: 'short' });
      const p = {}; for (const x of f.formatToParts(new Date(t * 1000))) p[x.type] = x.value;
      return { day: `${p.year}-${p.month}-${p.day}`, hm: `${String(+p.hour % 24)}:${p.minute}`, wd: p.weekday, md: `${+p.month}/${+p.day}` };
    } catch (e) { const d = new Date(t * 1000).toISOString(); return { day: d.slice(0, 10), hm: d.slice(11, 16), wd: '', md: d.slice(5, 10) }; }
  }
  /** "9:30 ET" today, "Tue 9:30 ET" this week, "11/24 9:30 ET" older */
  function when(t, nowS) {
    const a = etParts(t), b = etParts(nowS);
    if (a.day === b.day) return `${a.hm} ET`;
    return (nowS - t < 6 * 86400 ? a.wd : a.md) + ` ${a.hm} ET`;
  }

  // ------------------------------------------------------------------------------------------------ the posts in an ntfy answer
  function posts(text) {
    const out = [];
    for (const line of String(text || '').split('\n')) {
      if (!line.trim()) continue;
      let m, j;
      try { m = JSON.parse(line); j = JSON.parse(m.message); } catch (e) { continue; }
      if (!isObj(m) || !isObj(j)) continue;
      const mt = okN(+m.time) ? +m.time : 0;
      if (j.kind === 'le-live' && okN(+j.t)) out.push(j);
      else if (j.kind === 'le-live-ext' && isObj(j.x)) out.push(Object.assign({}, j.x, { t: +((isObj(j.reporter) && j.reporter.t) || j.rt || mt) || 0, ext: 1 }));
    }
    return out;
  }

  // ------------------------------------------------------------------------------------------------ one post -> notices
  const WHY = { STOP: 'at the stop', TARGET: 'at the target', BE: 'at breakeven', TIME: 'at the time exit', EOD: 'at the day\'s end', FLAT: 'flat at the day\'s end', MANUAL: 'by hand' };
  function extract(post) {
    const p = isObj(post) ? post : {}, out = [], pt = okN(+p.t) ? +p.t : 0;
    const add = (t, cat, text, key) => { const s = sentence(text); if (okN(t) && t > 0 && s && CATS.includes(cat)) out.push({ t: Math.round(t), cat, text: s, key: key || `${cat}|${Math.round(t)}|${s}` }); };
    // NinjaTrader's own $ today per account id (row: [last4, id, side, open $, balance, today $, age s])
    const ntDay = {};
    const nt = isObj(p.nt) ? p.nt : null;
    if (nt) for (const r of arr(nt.a)) if (Array.isArray(r) && r[1] && okN(r[5])) ntDay[String(r[1])] = r[5];
    // the trades (feed_trades.compact): [entry_t, exit_t, dir, qty, entry, stop, target, why, $, R]
    const at = isObj(p.at) ? p.at : null;
    const dayOf = pt ? etParts(pt).day : '';
    for (const a of at ? arr(at.a) : []) {
      if (!isObj(a)) continue;
      const nm = nameOf(a.id), trs = arr(a.tr).filter((r) => Array.isArray(r) && okN(r[0]));
      const closedToday = trs.filter((r) => okN(r[1]) && okN(r[8]) && dayOf && etParts(r[1]).day === dayOf);
      const botDay = closedToday.reduce((s, r) => s + r[8], 0), nd = ntDay[String(a.id)];
      for (const r of trs) {
        const side = r[2] > 0 ? 'LONG' : r[2] < 0 ? 'SHORT' : 'trade';
        add(r[0], 'trades', `${nm}: ${side} opened${okN(r[3]) ? `, size ${r[3]}` : ''}${okN(r[4]) ? ` at ${px(r[4])}` : ''}${okN(r[5]) ? `, stop ${px(r[5])}` : ''}${okN(r[6]) ? `, target ${px(r[6])}` : ''}`, `open|${a.id}|${r[0]}`);
        if (okN(r[1])) {
          let s = `${nm}: ${side} closed ${WHY[String(r[7] || '').toUpperCase()] || ''}`.replace(/\s+$/, '') + (okN(r[8]) ? `, ${usd(r[8], true)}` : '') + (okN(r[9]) ? ` (${r[9] > 0 ? '+' : ''}${r[9].toFixed(1)}R)` : '');
          if (okN(nd) && closedToday.includes(r) && Math.abs(nd - botDay) > 25) s += `. NinjaTrader shows ${usd(nd, true)} for the day on this account`;
          add(r[1], 'trades', s, `close|${a.id}|${r[0]}`);
        }
      }
    }
    // the board's events: [t, kind, acct, text]
    const brd = isObj(p.brd) ? p.brd : null;
    for (const e of brd ? arr(brd.ev) : []) {
      if (!Array.isArray(e) || !okN(e[0])) continue;
      const kind = String(e[1] || ''), cat = KIND[kind] || 'updates';
      add(e[0], cat, e[3], `ev|${e[0]}|${kind}|${scrub(e[3]).slice(0, 60)}`);
    }
    // the ONE thing at the PC, and the version the PC runs
    const ck = isObj(p.ck) ? p.ck : null;
    if (ck && isObj(ck.need) && ck.need.t && pt) add(pt, 'problems', `Needs you at the PC: ${ck.need.t}`, `need|${ck.need.k || ''}|${scrub(ck.need.t).slice(0, 60)}`);
    if (ck && isObj(ck.up) && ck.up.v && pt) add(pt, 'updates', `The PC runs version ${String(ck.up.v).replace(/[^0-9a-z.-]/gi, '').slice(0, 12)}`, `ver|${String(ck.up.v).slice(0, 40)}`);
    return out;
  }

  /** one list, newest first, each key once (its first time kept: "PC needs you" / a version is dated when it first showed) */
  function merge(old, fresh, nowS) {
    const now = okN(nowS) ? nowS : Date.now() / 1000, by = new Map();
    for (const x of [...arr(old), ...arr(fresh)]) {
      if (!isObj(x) || !okN(x.t) || !CATS.includes(x.cat) || typeof x.text !== 'string' || !x.key) continue;
      if (x.t < now - MAX_AGE_S || x.t > now + 600) continue;
      const k = String(x.key), cur = by.get(k);
      if (!cur || x.t < cur.t && /^(need|ver)\|/.test(k)) by.set(k, { t: x.t, cat: x.cat, text: sentence(x.text), key: k });
      else if (cur && !/^(need|ver)\|/.test(k)) by.set(k, { ...cur, text: sentence(x.text) });   // a closed trade's sentence can gain NinjaTrader's number
    }
    // the combo_trade "opened" notice says what a trade row (with its prices) already says: folded into it (within 3 minutes)
    const opens = [...by.values()].filter((x) => x.key.indexOf('open|') === 0).map((x) => x.t);
    for (const [k, x] of by) if (/^ev\|\d+\|combo_trade\|/.test(k) && /opened/i.test(x.text) && opens.some((t) => Math.abs(t - x.t) <= 180)) by.delete(k);
    return [...by.values()].sort((a, b) => b.t - a.t).slice(0, KEEP);
  }

  /** the headline's problem (night-d-polish 2026-12-10): the newest problem of the last 24 h that no LATER recovery notice answers.
   *  A recovery answers a "bot server is down / stopped" problem only when it is a later "Bot started" / "Bot running" notice; every other
   *  problem (NinjaTrader closed, a rejected order, an account locked...) stays open until it ages out, so nothing real is hidden.
   *  Returns { open: item | null, fixed: { t: the problem's, by: the recovery's } | null (newest resolved one, only when nothing is open) }. */
  const DOWN = /bot server is down|bot (?:is )?(?:stopped|down)|bots_back|server (?:is )?down|PC SILENT/i, BACK = /^bot (?:started|running)\b/i;
  const HEALED = /^PC posts were silent .*\bok\)/i;   // the PC's own note that it already came back: over, not open
  function openProblem(list, nowS) {
    const now = okN(nowS) ? nowS : Date.now() / 1000, L = arr(list).filter((x) => isObj(x) && okN(x.t) && now - x.t < 86400 && x.t <= now + 600);
    const back = L.filter((x) => x.cat === 'updates' && BACK.test(String(x.text || ''))).map((x) => x.t);
    let fixed = null;
    for (const x of L.filter((y) => y.cat === 'problems' && !HEALED.test(String(y.text || ''))).sort((a, b) => b.t - a.t)) {
      const by = DOWN.test(String(x.text || '')) ? back.filter((t) => t > x.t).sort((a, b) => a - b)[0] : null;
      if (by == null) return { open: x, fixed: null };
      if (!fixed) fixed = { t: x.t, by };
    }
    return { open: null, fixed };
  }

  const ICON = { trades: '↗', money: '$', problems: '!', updates: '↻' };
  function view(list, filter, nowS) {
    const now = okN(nowS) ? nowS : Date.now() / 1000, L = arr(list).filter((x) => isObj(x) && CATS.includes(x.cat));
    const counts = { all: Math.min(L.length, SHOW) };
    for (const c of CATS) counts[c] = L.filter((x) => x.cat === c).length;
    const f = CATS.includes(filter) ? filter : 'all';
    const rows = L.filter((x) => f === 'all' || x.cat === f).slice(0, SHOW).map((x) => ({ t: x.t, cat: x.cat, icon: ICON[x.cat], when: when(x.t, now), text: x.text,
      good: x.cat === 'money' || (x.cat === 'trades' && /, \+\$/.test(x.text)), bad: x.cat === 'problems' || (x.cat === 'trades' && /, -\$/.test(x.text)) }));
    return { filter: f, rows, counts };
  }

  const API = { KEEP, SHOW, CATS, KIND, nameOf, scrub, when, etParts, posts, extract, merge, view, openProblem };
  root.ALERTS_CORE = API;
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
})(typeof window !== 'undefined' ? window : globalThis);
