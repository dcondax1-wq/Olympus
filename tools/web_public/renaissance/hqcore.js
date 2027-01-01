// BOTS HQ + MFFU CENTER core (PROJECT ASCEND 3.7 / 3.8, day-ascend-bots 2026-12-09). The pure part: no DOM, no fetch, no storage.
// Classic script (window.HQ_CORE) and a CommonJS module for node tests (tests/test_ascend_bots.py).
// Read only toward trading: every line here only READS what the bots already publish (the PC's ntfy status post merged by
// ../pc_feed.js: pc_verdict, ar, board.lit / atlas, nt, mf, at, k7, life, fq, reporter, ck, rd; ../trading/trades.json live rows;
// ../nq/week_review.json; ../nq/news_week.json; ../money/truth.json). Nothing here decides, sizes, arms or routes a trade.
// Honest by construction: a number with no source is null and the page says so; every block carries the time of its source;
// sim / eval P&L is labeled sim (MFFU sim-funded accounts start at $0 and show the profit as the balance); the Monte Carlo is an
// ESTIMATE resampled from real trades with its assumptions listed. a hidden bot (the owner's switch) and the Rapid EOD 50K #3 slot (not bought,
// owner 2026-12-07) never appear. Never an account id or number: accounts are named by the owner's names.
//   slugOf(id) / BOTS / ACCOUNTS / RULES / RULE_HISTORY
//   feed(lite, now)                      -> {t, age, state: live|old|none, verdict, heard, server, nt, market}
//   accounts(lite, now)                  -> [account]  (the real accounts the PC reports, never a slot that never traded)
//   trades(lite, tradesFile)             -> [trade]    (live only, merged and de-duplicated, newest first)
//   stats(list, now) / pnl(list, now, todayMap) / freq(list, now)
//   why(bot, ctx)                        -> {tone, head, sub, src}  the plain "why now" card
//   botView(key, ctx) / fleetBots(ctx)   the 3.7 pages
//   mffuView(slug, ctx) / fleetMffu(ctx) the 3.8 pages
//   mc(opts) / exposure(ctx) / clocks(lite, accts, now)
(function (root) {
  'use strict';
  const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
  const arr = (x) => (Array.isArray(x) ? x : []);
  const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
  const r2 = (v) => Math.round(v * 100) / 100;
  const TZ = 'America/New_York';
  const LIVE_S = 30 * 60;                 // a PC post older than this is "old" (the Board's PC SILENT line)
  const DOWN_S = 2 * 3600;                // ren-live.js: no word for 2 h = the PC is silent

  // ------------------------------------------------------------------------------------------------ names, never ids
  const SLUG = { mffu50k_eval: 'z50k', lit: 'z50k', zlarior: 'z50k', z50k: 'z50k', main: 'z50k', b25k_2: 'z25k2', 'x:b25k_2': 'z25k2', z25k2: 'z25k2',
                 fresh25: 'z25k2', acctb25k_2x: 'z25k2', atlas: 'atlas', atlas25f: 'atlas', acct_b: 'atlas', acctb: 'atlas', rapid: 'rapid1',
                 rapid25: 'rapid1', acctr: 'rapid1', rapid2: 'rapid2', acctr2: 'rapid2', rapid3: 'rapid3', acctr3: 'rapid3' };
  const NOT_BOUGHT = new Set(['rapid3']);           // owner 2026-12-07 21:50 ET: the Rapid EOD 50K #3 slot was never bought (STATE.md)
  // hidden bots (the owner's switch: dashboard_view.json "hidden_bots", engine/hidden_bots.py). This file never names one: accounts
  // and trades are an ALLOW list (only the bots in ACCOUNTS are drawn, so a hidden or unknown bot never shows), and free text drops the
  // sentences that name a bot on the switch's list: window.OLY_HIDDEN, the "hidden_bots" stamp a source carries (context() reads
  // each), or the list hqui.js hands over (hide(): the last list an Olympus page saw).
  const SHOWN_BOTS = new Set(['lit', 'zlarior', 'atlas', 'rapid']);
  let HIDE = null;
  const listOf = (v) => (Array.isArray(v) ? v.map((x) => String(x == null ? '' : x).trim().toLowerCase()).filter(Boolean) : null);
  function hidden() { const O = root.OLY_HIDDEN, L = O ? listOf(O.list) : null; return L || HIDE || []; }
  function hide(v) { const L = listOf(v); if (L) HIDE = L; return hidden(); }
  function seenHidden(doc) { if (isObj(doc)) hide(Array.isArray(doc.hidden_bots) ? doc.hidden_bots : isObj(doc.board) ? doc.board.hidden_bots : null); }
  function hiddenRx() {
    const L = hidden();
    return L.length ? new RegExp('(?<![a-z])(?:' + L.map((b) => b.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')', 'i') : null;
  }
  function botShown(b) { const s = String(b == null ? '' : b).trim().toLowerCase(); return !s || (SHOWN_BOTS.has(s) && !hidden().includes(s)); }
  // the account table: owner names (engine/mffu_view.owner_name), which bot trades it, which MFFU plan (docs/ACCOUNT_RULES.md)
  const ACCOUNTS = {
    z50k: { name: 'Zlarior 50K', bot: 'lit', plan: 'builder50k', card: 'lit', ids: ['mffu50k_eval', 'lit'] },
    z25k2: { name: 'Zlarior 25K #2', bot: 'lit', plan: 'builder25k', card: null, ids: ['b25k_2', 'x:b25k_2'] },
    atlas: { name: 'ATLAS 25K', bot: 'atlas', plan: 'builder25k', card: 'atlas', ids: ['atlas'] },
    rapid1: { name: 'Rapid EOD 25K', bot: 'rapid', plan: 'rapideod25k', card: null, ids: ['rapid'] },
    rapid2: { name: 'Rapid EOD 25K #2', bot: 'rapid', plan: 'rapideod25k', card: null, ids: ['rapid2'] },
  };
  const ORDER = ['z50k', 'z25k2', 'atlas', 'rapid1', 'rapid2'];
  function slugOf(id) {
    const s = String(id == null ? '' : id).trim().toLowerCase();
    if (!s) return null;
    if (SLUG[s]) return SLUG[s];
    if (/^rapid/.test(s)) return null;               // a Rapid slot the table does not know: never guessed onto another account
    return null;
  }
  const BOTS = {
    lit: { key: 'lit', name: 'Zlarior', method: 'LIT · liquidity sweeps', lane: 'lit', strategy: 'Waits for a liquidity sweep, an inducement and a 5-minute shift (CISD); stop 1 tick past the sweep, one target (the VIX band). 1 trade a day, entries 02:00-15:30 ET (STRATEGY.md).' },
    atlas: { key: 'atlas', name: 'ATLAS', method: 'EMA · MACD · S/R', lane: 'atlas', strategy: 'Three members (London EMA pullback, MACD at a sweep, New York S/R reclaim), each in its own hours; one far target.' },
    rapid: { key: 'rapid', name: 'Rapid accounts', method: 'LIT + ATLAS lanes', lane: null, strategy: 'The Rapid EOD evaluations take the LIT and ATLAS signals, with the Rapid rules: best day at most 30% of the profit, at least 4 trading days.' },
  };

  // ------------------------------------------------------------------------------------------------ MFFU's rules (the owner's plans)
  // docs/ACCOUNT_RULES.md + research/lit/mffu_rules.json (limits: builder_50k / builder_25k), checked 2026-12-02; the same numbers as
  // business/mffucenter.js RULES (tests/test_ascend_bots.py compares all three). Prices = the owner's real prices (CLAUDE.md).
  const RULES = {
    builder50k: { label: 'Builder 50K', family: 'builder', start: 50000, target: 3000, mll: 2000, lock: 100, dll: 1000, dll_soft: true, max_micros: 40, buffer: 2100,
                  first_above: 500, pay_min: 500, pay_max: 2000, split: 0.8, cons_funded: 0.5, cons_eval: null, min_days: 1, cycle_days: 2, max_payouts: 5, news_funded: true, price: 91.8 },
    builder25k: { label: 'Builder 25K', family: 'builder', start: 25000, target: 1500, mll: 1000, lock: 100, dll: 600, dll_soft: true, max_micros: 20, buffer: 1100,
                  first_above: 250, pay_min: 250, pay_max: 1000, split: 0.8, cons_funded: 0.5, cons_eval: null, min_days: 1, cycle_days: 2, max_payouts: 5, news_funded: true, price: 63 },
    rapideod25k: { label: 'Rapid EOD 25K', family: 'rapid', start: 25000, target: 1500, mll: 1000, lock: 100, dll: 500, dll_soft: true, max_micros: 20, buffer: 1100,
                   first_above: null, pay_min: 500, pay_max: null, split: 0.9, cons_funded: null, cons_eval: 0.3, min_days: 4, cycle_days: null, max_payouts: null, news_funded: false, price: 97.2 },
  };
  const FIRST_PAYOUT = { builder25k: { at: 1350, ask: 250 }, builder50k: { at: 2600, ask: 500 } };   // first at MFFU's minimum (owner 2026-11-23)
  const MAX_PAYOUT = { builder25k: { at: 2100, ask: 1000 }, builder50k: { at: 4100, ask: 2000 } };    // then the max request (docs/ACCOUNT_RULES.md)
  // rule history (research/lit/mffu_rules.json "built" / "changes_2026_11_17" / "rechecked"; docs/ACCOUNT_RULES.md "Last full check")
  const RULE_HISTORY = [
    { day: '2026-10-18', what: 'Rules file built from MFFU\'s help center' },
    { day: '2026-11-17', what: '10 rules confirmed or corrected: 1 eval day minimum, copy trading on your own accounts allowed, 5 sim funded in all, funded floor resets to $100 after the 1st payout, inactivity forfeits sim profits' },
    { day: '2026-11-20', what: 'Every account\'s rules re-checked (Builder 50K / 25K, Rapid EOD 25K with the $500 daily limit)' },
    { day: '2026-11-23', what: 'Daily rule watcher started on the PC (46 rules compared every weekday after 17:05 ET)' },
    { day: '2026-11-26', what: 'Live breach cooldown published: 21 days with no sim trading after a LIVE account breach' },
    { day: '2026-12-02', what: 'Full re-check: 46 of 46 rules unchanged, prices unchanged; the Rapid EOD live path now published' },
    { day: '2026-12-18', what: 'Daily watch: all 46 rules still match MFFU\'s help center' },
  ];
  const RULES_CHECKED = '2026-12-02';

  // ------------------------------------------------------------------------------------------------ time (New York)
  function parts(t) {
    const p = {};
    try {
      new Intl.DateTimeFormat('en-US', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', weekday: 'short', hourCycle: 'h23' })
        .formatToParts(new Date(t * 1000)).forEach((x) => { p[x.type] = x.value; });
    } catch (e) { const d = new Date(t * 1000 - 5 * 3600000); return { day: d.toISOString().slice(0, 10), min: d.getUTCHours() * 60 + d.getUTCMinutes(), wd: d.getUTCDay() }; }
    return { day: p.year + '-' + p.month + '-' + p.day, min: (+p.hour % 24) * 60 + +p.minute, wd: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(p.weekday) };
  }
  const etDate = (t) => parts(t).day;
  const tradingDay = (t) => parts(t + 6 * 3600).day;              // MFFU: 18:00 ET opens the next trading day
  const addDays = (d, n) => { const x = new Date(d + 'T12:00:00Z'); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
  const diffDays = (a, b) => Math.round((Date.parse(a + 'T12:00:00Z') - Date.parse(b + 'T12:00:00Z')) / 86400000);
  const isDay = (s) => typeof s === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(s);
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  function dayText(d, withWd) {
    if (!isDay(d)) return '';
    const x = new Date(d + 'T12:00:00Z');
    return (withWd ? WD[x.getUTCDay()] + ' ' : '') + MON[x.getUTCMonth()] + ' ' + x.getUTCDate();
  }
  function hm(min) { const h = Math.floor(min / 60) % 24, m = min % 60; return (h % 12 || 12) + ':' + String(m).padStart(2, '0') + ' ' + (h < 12 ? 'AM' : 'PM'); }
  const clock = (t) => (num(t) ? hm(parts(t).min) : '');
  /** "Wed 02:00-15:30 ET" -> "Wed 2:00 AM-3:30 PM ET" (the PC writes 24-hour clocks) */
  const ampm = (s) => String(s || '').replace(/\b(\d{2}):(\d{2})\b/g, (m, h, mi) => hm(+h * 60 + +mi));
  const hhmm12 = (s) => { const m = /^(\d{1,2}):(\d{2})/.exec(String(s || '')); return m ? hm(+m[1] * 60 + +m[2]) : ''; };
  function ago(s) {
    if (s == null || !Number.isFinite(s)) return 'time unknown';
    s = Math.max(0, Math.round(s));
    return s < 90 ? 'just now' : s < 5400 ? Math.round(s / 60) + ' min ago' : s < 2 * 86400 ? Math.round(s / 3600) + ' h ago' : Math.round(s / 86400) + ' days ago';
  }
  function when(t, now) {   // "Today 4:29 AM", "Wed Dec 2", "Nov 30"
    if (!num(t)) return '';
    const a = etDate(t), b = etDate(now), dd = diffDays(b, a);
    return dd === 0 ? 'Today ' + clock(t) : dd === 1 ? 'Yesterday ' + clock(t) : dd > 0 && dd < 7 ? dayText(a, true) : dayText(a);
  }
  function weekStart(day) { const x = new Date(day + 'T12:00:00Z'), wd = x.getUTCDay(); return addDays(day, -((wd + 6) % 7)); }

  // ------------------------------------------------------------------------------------------------ $ words
  function usd(v, sign, cents) {
    const x = num(v); if (x == null) return '-';
    const a = Math.abs(x), whole = !cents || Math.round(a) === a;
    const s = whole ? Math.round(a).toLocaleString('en-US') : a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    return (x < 0 && Math.round(a * (whole ? 1 : 100)) > 0 ? '−' : sign && x > 0 && Math.round(a) > 0 ? '+' : '') + '$' + s;
  }
  const tone = (v) => (num(v) == null ? '' : v > 0.5 ? 'pos' : v < -0.5 ? 'neg' : '');
  const pct = (v) => (num(v) == null ? '-' : Math.round(v * 100) + '%');
  /** text from the PC that is shown as is: never an account number, a Sim account name or the hidden bot */
  function clean(s, n) {
    let t = String(s == null ? '' : s).replace(/\s+/g, ' ').trim();
    if (!t) return '';
    const hx = hiddenRx();
    if (hx) t = t.split(/(?<=[.;])\s+/).filter((x) => !hx.test(x)).join(' ');
    t = t.replace(/\b(?:sim|acct|account)[ _-]?[a-z]*\d[\w-]*/gi, 'an account').replace(/(?<![\d.,$])\d{5,}(?![\d.,])/g, '…');
    return n && t.length > n ? t.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : t;
  }

  // ------------------------------------------------------------------------------------------------ the PC feed
  function feed(lite, now) {
    const L = isObj(lite) ? lite : null;
    if (!L) return { state: 'none', t: null, age: null, text: 'No PC report reached this phone: numbers that need the PC are blank.', verdict: null };
    const rep = isObj(L.reporter) ? L.reporter : {}, v = isObj(L.pc_verdict) ? L.pc_verdict : {};
    const t = num(rep.t) || num(L.t), age = t ? now - t : null;
    const down = v.code === 'DOWN' || v.code === 'SILENT' || v.code === 'OFF' || (age != null && age > DOWN_S);
    const state = age != null && age <= LIVE_S && !down ? 'live' : 'old';
    return { state, t, age, down, code: String(v.code || ''), label: clean(v.label, 40), reason: clean(v.reason, 160), level: String(v.level || ''),
             server: rep.server === true, nt: rep.nt === true, market: rep.market_open === true, hbT: num(L.t),
             text: state === 'live' ? 'Live from your PC · ' + ago(age) : down ? 'PC ' + (v.code === 'DOWN' ? 'bot down' : 'silent') + ' · last word ' + ago(age) : 'PC report ' + ago(age) };
  }
  const extT = (lite, k) => (isObj(lite) && isObj(lite[k]) && num(lite[k].t)) || (isObj(lite) && num(lite.ext_t)) || (isObj(lite) && num(lite.t)) || null;

  // ------------------------------------------------------------------------------------------------ accounts
  function rowsBy(lite, block) { const m = {}; for (const r of arr(isObj(lite) && isObj(lite[block]) ? lite[block].a : null)) if (isObj(r) && slugOf(r.id)) m[slugOf(r.id)] = r; return m; }
  function ntBy(lite) {
    const m = {}, t = isObj(lite) && isObj(lite.nt) ? num(lite.nt.t) : null;
    for (const r of arr(isObj(lite) && isObj(lite.nt) ? lite.nt.a : null)) {
      if (!Array.isArray(r)) continue; const s = slugOf(r[1]); if (!s) continue;
      const side = String(r[2] || ''), q = /^[LS](\d+)$/.exec(side);
      m[s] = { side: q ? (side[0] === 'L' ? 'LONG' : 'SHORT') : side === 'MIX' ? 'MIX' : 'FLAT', qty: q ? +q[1] : 0, open: num(r[3]), cash: num(r[4]), today: num(r[5]), t };
    }
    return m;
  }
  function lifeBy(lite) { const m = {}; const acc = isObj(lite) && isObj(lite.life) && isObj(lite.life.acc) ? lite.life.acc : {}; for (const k of Object.keys(acc)) { const s = slugOf(k); if (s && isObj(acc[k])) m[s] = acc[k]; } return m; }
  function armedOf(lite, slug) {
    const ar = isObj(lite) && isObj(lite.ar) ? lite.ar : null; if (!ar) return null;
    const k = { z50k: 'lit', z25k2: 'b25k_2', atlas: 'atlas', rapid1: 'rapid', rapid2: 'rapid2' }[slug];
    const v = arr(ar[k]); return v.length ? { on: v[0] === 1, armed: v[1] === 1 } : null;
  }
  /** an EOD-trailing floor read from the PC's published end-of-day closes (mf.eq): only an UPPER bound of the cushion, since a higher
   *  close before the shown days would lift the floor; null without closes */
  function floorFromCloses(eq, R) {
    const pts = arr(eq).map(num).filter((x) => x != null); if (!pts.length || !R) return null;
    const peak = Math.max(0, ...pts), floor = Math.min(peak - R.mll, R.lock);
    return { floor, room: pts[pts.length - 1] - floor, n: pts.length };
  }
  /** t-accounts 12-25: a STOPPED bot (or the paper adapter) posts its paper twin's balance ($50,012 while the 50K held $51,238):
   *  never an account's truth (same test as tools/board.py bot_stopped) */
  function paperPost(lite) { const pc = isObj(lite) && isObj(lite.pc) ? lite.pc : null; return !!pc && (pc.running === false || String(pc.adapter || '').toLowerCase() === 'paper'); }
  /** the last REAL report the site published (../board/board.json, the Board's own copy): { slug: {bal, room, floor (from the start), stage, t} } */
  function lastReport(board, now) {
    const m = {}, lim = (num(now) || Date.now() / 1000) + 300;      // never a row from the future (a pinned clock)
    for (const r of arr(isObj(board) ? board.accounts : null)) {
      if (!isObj(r) || r.plan_only || !/^PC/.test(String(r.src || '')) || num(r.balance) == null || !(num(r.src_t) <= lim)) continue;
      const s = arr(r.pc).map(slugOf).find(Boolean) || slugOf(r.key); if (!s || !ACCOUNTS[s] || NOT_BOUGHT.has(s)) continue;
      const R = RULES[ACCOUNTS[s].plan], room = num(r.room);
      m[s] = { bal: num(r.balance), profit: r2(num(r.balance) - R.start), room, floor: num(r.floor) != null ? r2(num(r.floor) - R.start) : room != null ? r2(num(r.balance) - R.start - room) : null,
               stage: /funded/i.test(String(r.stage || '')) ? 'funded' : 'eval', t: num(r.src_t) };
    }
    return m;
  }
  /** MFFU's 7-day clocks as the week file last saw them (../nq/week_review.json weeks[].clock), for the hours the PC's post carries none */
  function weekClocks(review, now, hand) {
    hand = hand || (isObj(review) ? review.hand : null);
    const today = etDate(num(now) || Date.now() / 1000), m = {}, w = arr(isObj(review) ? review.weeks : null).find((x) => isObj(x) && arr(x.clock).length);
    for (const c of w ? w.clock : []) {
      if (!isObj(c) || !isDay(c.hard) || (isDay(c.last_fill) && c.last_fill > today)) continue;
      const nm = String(c.name || '').trim().toLowerCase().replace(/ funded$/, ''), s = ORDER.find((k) => ACCOUNTS[k].name.toLowerCase() === nm) || slugOf(nm);
      const h = isObj(hand) && isDay(hand.day) && isDay(hand.next) && hand.day <= today && !(isDay(c.last_fill) && c.last_fill >= hand.day);   // the day he traded every account by hand starts a new 7 days
      if (s && ACCOUNTS[s] && !m[s]) m[s] = { lf: h ? hand.day : c.last_fill, dl: h ? hand.next : c.due, hard: h ? hand.next : c.hard, act: null, on: c.on === true, lvl: '', left: null };
    }
    return m;
  }
  /** the post with its paper money swapped for the last real report (board cards + accounts[]); the same object when the bot runs live */
  const PC_ID = { z50k: 'mffu50k_eval', z25k2: 'b25k_2', atlas: 'atlas', rapid1: 'rapid', rapid2: 'rapid2' };
  function realPost(lite, board, review, now) {
    if (isObj(lite) && !paperPost(lite)) return lite;
    const last = lastReport(board, now); if (!isObj(lite) && !Object.keys(last).length) return lite;
    // no post at all (the PC off past ntfy's 12 h): a post made of the last report alone, dated by it, the bot marked stopped
    const t0 = Math.max(0, ...Object.keys(last).map((k) => last[k].t || 0)) || null;
    const L = isObj(lite) ? JSON.parse(JSON.stringify(lite)) : { v: 1, kind: 'le-live', lite: true, t: t0, reporter: { t: t0 }, pc: { running: false, present: true, t: t0 } };
    if (!(isObj(L.k7) && arr(L.k7.a).length)) { const w = weekClocks(review, now), a = ORDER.filter((s) => w[s]).map((s) => ({ id: PC_ID[s], nm: ACCOUNTS[s].name, base: 'fill', ...w[s] })); if (a.length) L.k7 = { a }; }
    L.board = isObj(L.board) ? L.board : {}; L.accounts = [];
    for (const s of ORDER) {
      const A = ACCOUNTS[s], R = RULES[A.plan], x = last[s];
      if (!x) { if (A.card) delete L.board[A.card]; continue; }
      const goal = x.stage === 'funded' ? (FIRST_PAYOUT[A.plan] || {}).at : R.target;
      const money = { balance: x.bal, profit: x.profit, floor: x.floor != null ? r2(R.start + x.floor) : null, room: x.room, mll: R.mll, to_target: goal != null ? Math.max(0, r2(goal - x.profit)) : null };
      if (A.card) L.board[A.card] = { ...(isObj(L.board[A.card]) ? L.board[A.card] : { id: A.card, name: A.name, plan: R.label }), ...money, status: x.stage, badge: 'LAST REPORT', source: 'PC bot', src: 'nt', today_pnl: null, dll_used: null };
      L.accounts.push({ id: PC_ID[s], name: A.name, plan: R.label, kind: x.stage, source: 'pc', live: true, badge: 'LIVE', src: 'nt', conn: { present: true, running: false, t: x.t },
        eval: { ...money, start_balance: R.start, target_balance: x.stage === 'funded' ? null : R.start + R.target, status: x.stage === 'funded' ? 'funded' : 'active' } });
    }
    L.last_report_t = t0;
    return L;
  }
  function accounts(lite, now, more) {
    const M0 = isObj(more) ? more : {}, last = isObj(M0.last) ? M0.last : {}, wk = isObj(M0.clocks) ? M0.clocks : {}, paper = paperPost(lite);
    const mf = rowsBy(lite, 'mf'), k7 = rowsBy(lite, 'k7'), nt = ntBy(lite), life = lifeBy(lite), at = rowsBy(lite, 'at');
    const bd = isObj(lite) && isObj(lite.board) ? lite.board : {}, coreT = isObj(lite) ? num(lite.t) : null;
    const out = [];
    for (const slug of ORDER) {
      const A = ACCOUNTS[slug], m = mf[slug] || {}, n = nt[slug], lf = life[slug], card = !paper && A.card && isObj(bd[A.card]) ? bd[A.card] : null, seen = last[slug] || null;
      if (NOT_BOUGHT.has(slug)) continue;
      const traded = arr(m.eq).length > 0 || num(m.td) > 0 || !!at[slug];
      if (!traded && !(card && num(card.balance) != null) && !seen) continue;    // a slot that never traded (not bought / not started) is not an account
      const R = RULES[A.plan];
      const stage = /funded/i.test(String((lf && lf.stage) || (card && card.status) || '')) || (m.f && isObj(m.f)) || (seen && seen.stage === 'funded') ? 'funded' : 'eval';
      // balance: NinjaTrader's cash row (nt) when the post has it, else the bot's card, else the lifecycle copy
      const bal = n && n.cash != null ? { v: n.cash, src: 'NinjaTrader', t: n.t } : card && num(card.balance) != null ? { v: num(card.balance), src: 'the bot', t: coreT }
        : seen ? { v: seen.bal, src: 'last PC report', t: seen.t }
        : lf && num(lf.bal) != null && !paper ? { v: num(lf.bal), src: 'the PC ledger', t: extT(lite, 'life') } : null;
      // a sim-funded account's NinjaTrader row counts from $0 like MFFU (ATLAS: 867, not 25,867): profit = the row itself
      const fromZero = bal && bal.src === 'NinjaTrader' && bal.v < R.start / 2;
      const profit = bal ? r2(fromZero ? bal.v : bal.v - R.start) : null;
      let floor = null, room = null, roomSrc = null, roomT = null;
      if (card && num(card.room) != null) { room = num(card.room); floor = num(card.floor) != null ? r2(num(card.floor) - R.start) : null; roomSrc = 'pc'; roomT = coreT; }
      else if (seen && seen.floor != null && profit != null && (bal.src === 'last PC report' || !(arr(m.eq).length))) { floor = seen.floor; room = r2(profit - seen.floor); roomSrc = 'last'; roomT = seen.t; }
      else { const f = floorFromCloses(m.eq, R); if (f && profit != null) { floor = f.floor; room = r2(profit - f.floor); roomSrc = 'closes'; roomT = num(isObj(lite.mf) && lite.mf.t); } }
      const fund = isObj(m.f) ? m.f : null;
      const goal = stage === 'funded' ? (FIRST_PAYOUT[A.plan] || (R.family === 'rapid' ? { at: R.buffer + R.pay_min, ask: R.pay_min } : null)) : { at: R.target, ask: null };
      const today = n && n.today != null ? n.today : card && num(card.today_pnl) != null ? num(card.today_pnl) : null;
      const pcRow = k7[slug] || null, wkRow = wk[slug] || null, clockRow = pcRow && !(wkRow && isDay(wkRow.lf) && isDay(pcRow.lf) && wkRow.lf > pcRow.lf) ? pcRow : wkRow;
      out.push({ slug, name: A.name + (stage === 'funded' ? ' funded' : ''), bot: A.bot, plan: A.plan, rules: R, stage,
        balance: bal, fromZero: !!fromZero, profit, mffuBalance: stage === 'funded' ? profit : bal ? bal.v : null,   // MFFU shows a sim-funded account from $0
        start: R.start, goal: goal ? goal.at : null, toGo: goal && profit != null ? Math.max(0, r2(goal.at - profit)) : null, progress: goal && profit != null ? Math.max(0, Math.min(1, profit / goal.at)) : null,
        floor, room, roomSrc, roomT, mll: R.mll, locked: floor != null && floor >= R.lock,
        today, todaySrc: n && n.today != null ? 'NinjaTrader' : card ? 'the bot' : null,
        dll: card && num(card.dll) != null ? { v: num(card.dll), used: num(card.dll_used) || 0 } : R.dll ? { v: R.dll, used: null } : null,
        position: n && n.side !== 'FLAT' ? { side: n.side, qty: n.qty, open: n.open, t: n.t } : null, posKnown: !!n,
        armed: armedOf(lite, slug), window: card && isObj(card.window) ? { open: !!card.window.open, text: ampm(clean(card.window.text, 80)) } : null,
        waiting: card ? ampm(clean(card.waiting, 160)) : '', tradesToday: card ? num(card.trades_today) : null, maxDay: card ? num(card.max_day) : null,
        statsKnown: !!mf[slug], stats: { sd: isDay(m.sd) ? m.sd : null, td: num(m.td) || 0, lt: isDay(m.lt) ? m.lt : null, n: num(m.n) || 0, w: num(m.w) || 0, pf: num(m.pf), aw: num(m.aw), al: num(m.al),
                 bt: num(m.bt), wt: num(m.wt), ct: num(m.ct), bd: Array.isArray(m.bd) ? { day: m.bd[0], v: num(m.bd[1]) } : null, wd: Array.isArray(m.wd) ? { day: m.wd[0], v: num(m.wd[1]) } : null,
                 eq: arr(m.eq).map(num).filter((x) => x != null), t: num(isObj(lite) && isObj(lite.mf) && lite.mf.t) },
        fund: fund ? { cycle: num(fund.cp), best: num(fund.bd), days: num(fund.cd), from: isDay(fund.ef) ? fund.ef : null, taken: num(fund.pn) || 0, maxReq: num(fund.mr),
                       status: String(fund.st || ''), first: isDay(fund.ft) ? fund.ft : null, paid: num(fund.pt) || 0, firstAtMin: fund.fm === 1 } : null,
        clock: clockRow ? { last: isDay(clockRow.lf) ? clockRow.lf : null, due: isDay(clockRow.dl) ? clockRow.dl : null, hard: isDay(clockRow.hard) ? clockRow.hard : null,
                            act: isDay(clockRow.act) ? clockRow.act : null, on: clockRow.on === true, lvl: String(clockRow.lvl || ''), left: num(clockRow.left) } : null,
        since: lf && num(lf.since) ? num(lf.since) : null, life: lf ? String(lf.stage || '') : '' });
    }
    return out;
  }

  // ------------------------------------------------------------------------------------------------ trades (live only)
  const EXIT = { TARGET: 'Target hit: price ran to the one target.', STOP: 'Stopped: price went back through the stop, the planned loss (size follows the stop).',
                 BE: 'Break-even: the stop had moved to entry once price went its way, then price came back.', TIME: 'Time exit: no follow-through, closed by the time rule.',
                 EOD: 'Flat by the close (15:55 ET).', FLAT: 'Flat by the close (15:55 ET).', 'HAND CLOSE': 'Closed by hand at NinjaTrader.', MANUAL: 'Closed by hand.',
                 GIVEBACK: 'Giveback: it had been in profit, then a candle closed back through the entry.', CUT: 'Cut by the 15-minute check.', KILL: 'Kill switch.', DLL: 'Daily loss limit.' };
  function explain(k) {
    const s = String(k || '').toUpperCase().trim();
    if (/MOVED/.test(s)) return 'Stopped after the stop was moved by hand.';
    return EXIT[s] || EXIT[s.split(' ')[0]] || (s ? 'Closed: ' + s.toLowerCase() + '.' : 'Closed.');
  }
  function trades(lite, file) {
    const m = new Map();
    const add = (x) => { if (!x || !x.slug || !num(x.t)) return; const k = x.slug + ':' + Math.floor(x.t / 60); const o = m.get(k); m.set(k, o ? { ...o, ...Object.fromEntries(Object.entries(x).filter(([, v]) => v != null && v !== '')) } : x); };
    for (const r of arr(isObj(file) ? file.trades : null)) {
      if (!isObj(r) || r.src !== 'live') continue; const slug = slugOf(r.ak) || (r.bot === 'ATLAS' && !r.ak ? 'atlas' : !r.ak ? 'z50k' : null);
      if (!slug || NOT_BOUGHT.has(slug) || !botShown(r.bot)) continue;
      const risk = num(r.risk_usd) != null ? num(r.risk_usd) : num(r.risk) != null ? num(r.risk) : null;
      add({ slug, bot: ACCOUNTS[slug] ? ACCOUNTS[slug].bot : 'lit', sig: String(r.bot || '').toUpperCase() === 'ATLAS' ? 'atlas' : 'lit', t: num(r.t), xt: num(r.xt), side: String(r.side || '').toUpperCase() === 'SHORT' ? 'SHORT' : 'LONG', qty: num(r.q),
            entry: num(r.e), stop: num(r.s), target: num(r.tg), exit: num(r.x), kind: String(r.k || '').toUpperCase(), usd: num(r.usd), r: num(r.r), risk, member: String(r.m || ''),
            day: isDay(r.day) ? r.day : null, src: 'history' });
    }
    for (const row of arr(isObj(lite) && isObj(lite.at) ? lite.at.a : null)) {
      const slug = isObj(row) ? slugOf(row.id) : null; if (!slug || NOT_BOUGHT.has(slug)) continue;
      for (const x of arr(row.tr)) {
        if (!Array.isArray(x) || !num(x[0])) continue;
        const open = x[1] == null, e = num(x[4]), s = num(x[5]), q = num(x[3]);
        add({ slug, bot: ACCOUNTS[slug].bot, t: num(x[0]), xt: num(x[1]), side: num(x[2]) === -1 ? 'SHORT' : 'LONG', qty: q, entry: e, stop: s, target: num(x[6]), exit: null,
              kind: open ? 'OPEN' : String(x[7] || '').toUpperCase(), usd: open ? null : num(x[8]), r: open ? null : num(x[9]),
              risk: e != null && s != null && q ? r2(Math.abs(e - s) * 2 * q) : null, member: '', day: tradingDay(num(x[1]) || num(x[0])), src: 'pc', open });
      }
    }
    return [...m.values()].map((x) => ({ ...x, day: x.day || tradingDay(x.xt || x.t), open: !!x.open || x.kind === 'OPEN', why: x.kind === 'OPEN' ? 'Open now.' : explain(x.kind) }))
      .sort((a, b) => b.t - a.t || (a.slug < b.slug ? -1 : 1));
  }

  // ------------------------------------------------------------------------------------------------ stats
  function stats(list) {
    const c = arr(list).filter((x) => !x.open && num(x.usd) != null).slice().sort((a, b) => (a.xt || a.t) - (b.xt || b.t));
    const n = c.length; if (!n) return { n: 0 };
    const w = c.filter((x) => x.usd > 0.5), l = c.filter((x) => x.usd < -0.5);
    const sw = w.reduce((a, x) => a + x.usd, 0), sl = l.reduce((a, x) => a + x.usd, 0), net = c.reduce((a, x) => a + x.usd, 0);
    let eq = 0, peak = 0, dd = 0, run = 0, maxRun = 0;
    for (const x of c) { eq += x.usd; peak = Math.max(peak, eq); dd = Math.min(dd, eq - peak); if (x.usd < -0.5) { run += 1; maxRun = Math.max(maxRun, run); } else if (x.usd > 0.5) run = 0; }
    const rs = c.map((x) => num(x.r)).filter((x) => x != null);
    return { n, wins: w.length, losses: l.length, scratch: n - w.length - l.length, winRate: w.length / n, pf: l.length ? sw / -sl : null, net: r2(net), exp: r2(net / n),
             expR: rs.length ? r2(rs.reduce((a, b) => a + b, 0) / rs.length) : null, avgWin: w.length ? r2(sw / w.length) : null, avgLoss: l.length ? r2(sl / l.length) : null,
             maxDD: r2(dd), maxLossRun: maxRun, lossRun: run, from: c[0].day, to: c[n - 1].day, best: r2(Math.max(...c.map((x) => x.usd))), worst: r2(Math.min(...c.map((x) => x.usd))) };
  }
  /** signals = one bot entry copied to several accounts counts once (the same entry minute) */
  function freq(list, now) {
    const c = arr(list).filter((x) => num(x.t)); if (!c.length) return { signals: 0, perWeek: null };
    const sig = new Set(c.map((x) => x.bot + ':' + Math.floor(x.t / 60))), first = Math.min(...c.map((x) => x.t));
    const weeks = Math.max(1, (now - first) / (7 * 86400));
    return { signals: sig.size, perWeek: Math.round(sig.size / weeks * 10) / 10, since: tradingDay(first), weeks: Math.round(weeks * 10) / 10 };
  }
  function pnl(list, now) {
    const today = tradingDay(now), ws = weekStart(today), ms = today.slice(0, 7);
    const c = arr(list).filter((x) => !x.open && num(x.usd) != null);
    const sum = (f) => { const s = c.filter(f); return { v: s.length ? r2(s.reduce((a, x) => a + x.usd, 0)) : 0, n: s.length }; };
    return { day: sum((x) => x.day === today), week: sum((x) => x.day >= ws && x.day <= today), month: sum((x) => String(x.day).slice(0, 7) === ms), today, ws };
  }

  // ------------------------------------------------------------------------------------------------ news + windows
  function newsAhead(news, now, days) {
    const today = etDate(now), out = [];
    for (const e of arr(isObj(news) ? news.events : null)) {
      if (!isObj(e) || !isDay(e.date) || e.date < today || diffDays(e.date, today) > (days == null ? 1 : days)) continue;
      if (String(e.impact || 'high') !== 'high') continue;
      const m = /^(\d{1,2}):(\d{2})$/.exec(String(e.time || ''));
      if (e.date === today && m && parts(now).min > +m[1] * 60 + +m[2] + 30) continue;    // already behind us
      out.push({ day: e.date, time: String(e.time || ''), at: hhmm12(e.time), title: clean(e.title, 60), today: e.date === today });
    }
    return out.sort((a, b) => (a.day + a.time).localeCompare(b.day + b.time));
  }
  /** CME closures and early halts (minutes after 00:00 ET): the same lists as ../trading/tradingcore.js SHUT / HALTS (tests/test_accounts_gauge.py compares them) */
  const SHUT = ['2026-12-25', '2027-01-01', '2027-12-24'];
  const HALTS = { '2026-12-24': 795, '2027-01-18': 780, '2027-02-15': 780, '2027-03-26': 555, '2027-05-31': 780, '2027-06-18': 780, '2027-07-05': 780, '2027-09-06': 780, '2027-11-25': 780, '2027-11-26': 795 };
  /** LIT's own window when the bot's card has none: entries 02:00-15:30 ET on days the market trades, to 5 minutes before an early halt */
  function litWindow(now) {
    const m = parts(now).min, today = etDate(now);
    const trades = (d) => { const w = new Date(d + 'T12:00:00Z').getUTCDay(); return w >= 1 && w <= 5 && SHUT.indexOf(d) < 0; };
    const end = (d) => Math.min(930, HALTS[d] ? HALTS[d] - 5 : 930), hm = (x) => { const h = Math.floor(x / 60); return (h % 12 || 12) + ':' + String(x % 60).padStart(2, '0') + (h < 12 ? ' AM' : ' PM'); };
    if (trades(today) && m >= 120 && m < end(today)) return { open: true, text: 'entry window open until ' + hm(end(today)) + ' ET', src: '' };
    let d = today, k = 0;
    if (!trades(d) || m >= end(d)) { do { d = addDays(d, 1); k += 1; } while (!trades(d) && k < 12); }
    return { open: false, text: 'next entry window ' + (d === today ? 'today' : dayText(d, true)) + ' 2:00 AM-' + hm(end(d)) + ' ET', src: '' };
  }

  // ------------------------------------------------------------------------------------------------ "why now", in plain words
  function join(a, b) { a = String(a || '').trim(); b = String(b || '').trim(); if (!a) return b; if (!b) return a; return (/[.!?…)]$/.test(a) ? a : a.replace(/[,;:]$/, '') + '…') + ' ' + b; }
  function why(botKey, ctx) {
    const F = ctx.feed, accts = arr(ctx.accounts).filter((a) => a.bot === botKey), L = ctx.lite;
    const card = botKey === 'lit' ? accts.find((a) => a.slug === 'z50k') : botKey === 'atlas' ? accts.find((a) => a.slug === 'atlas') : null;
    const src = F.t ? 'PC report ' + ago(F.age) : 'no PC report';
    if (!accts.length) return { tone: 'none', head: 'No account reported', sub: 'The PC post lists no account for this bot.', src };
    if (F.state === 'none') return { tone: 'none', head: 'Unknown: no PC report', sub: 'The phone could not read the PC\'s status post, so it cannot say what the bot is doing.', src };
    if (F.down) return { tone: 'bad', head: F.code === 'DOWN' ? 'Stopped: the bot is down on the PC' : 'Unknown: the PC went quiet', sub: (F.reason || F.label || 'No word from the PC') + ' (last word ' + ago(F.age) + ')', src };
    const off = accts.filter((a) => a.armed && !(a.armed.on && a.armed.armed));
    const open = accts.filter((a) => a.position);
    if (open.length) {
      const a = open[0], p = a.position;
      return { tone: 'trade', head: 'In a trade: ' + p.side.toLowerCase() + ' ' + (p.qty || '') + ' micro' + (p.qty === 1 ? '' : 's') + ' on ' + a.name,
               sub: (p.open != null ? 'Open ' + usd(p.open, true) + ' (NinjaTrader, sim). ' : '') + (open.length > 1 ? open.length + ' accounts hold this signal.' : ''), src };
    }
    const ep = isObj(L) && isObj(L.ep) && num(L.ep.until) && ctx.now < L.ep.until ? L.ep : null;   // day-1222-f-truth: the owner's entry pause
    if (ep) return { tone: 'wait', head: 'Paused until ' + ep.label + ' (your call)', sub: 'No new trades on any account until then.' + (ep.ka === true ? ' The 7-day keep-alive (1 MNQ) stays on.' : ''), src };
    if (off.length === accts.length) return { tone: 'warn', head: 'Not armed: the bot is not placing orders', sub: 'The PC says the ' + BOTS[botKey].name + ' lane is ' + (off[0].armed.on ? 'on but not armed' : 'off') + ' on ' + off.map((a) => a.name).join(', ') + '. Only you arm it.', src };
    if (card && card.maxDay && card.tradesToday != null && card.tradesToday >= card.maxDay) return { tone: 'done', head: 'Done for today', sub: card.tradesToday + ' of ' + card.maxDay + ' trade' + (card.maxDay === 1 ? '' : 's') + ' a day already taken. ' + (card.window ? card.window.text.replace(/^next/, 'Next') + '.' : ''), src };
    const ahead = newsAhead(ctx.news, ctx.now, 0).filter((e) => e.today);
    const rapidFunded = accts.some((a) => a.rules.family === 'rapid' && a.stage === 'funded');
    if (rapidFunded && ahead.length) return { tone: 'warn', head: 'Standing aside around ' + ahead[0].title.replace(/\s*\(.*\)$/, '') + ' ' + ahead[0].at, sub: 'MFFU: Rapid sim-funded accounts stay flat with no order from 2 min before to 2 min after Tier-1 news.', src };
    const w = (card && card.window) || (botKey === 'lit' || botKey === 'rapid' ? litWindow(ctx.now) : null);
    const said = card ? card.waiting : '';
    const ms = botKey === 'lit' && isObj(L) ? ampm(clean(L.model_state, 140)) : '';
    const newsLine = ahead.length ? 'Heads-up: ' + ahead.map((e) => e.title.replace(/\s*\(.*\)$/, '') + ' ' + e.at).join(', ') + ' today (MFFU allows news on these accounts).' : '';
    if (w && w.open) return { tone: 'watch', head: 'Watching for a setup', sub: join(said || ms || 'Entry window open.', newsLine), src };
    if (w) return { tone: 'wait', head: 'Waiting: ' + w.text.replace(/^next entry window /, 'next window ').replace(/^entry window/, 'window'), sub: join(said || ms, newsLine), src: src + (w.src ? ' · ' + w.src : '') };
    return { tone: 'watch', head: 'Live and flat', sub: join(said || ms || 'No window published for this bot.', newsLine), src };
  }

  // ------------------------------------------------------------------------------------------------ 3.7 one page per bot
  function execution(botKey, lite) {
    const fq = isObj(lite) && isObj(lite.fq) ? lite.fq : null;
    const ex = fq && isObj(fq.ex) && botKey === 'lit' ? fq.ex : null;
    const checks = arr(fq && fq.fc).filter((r) => Array.isArray(r) && (botKey === 'rapid' ? false : String(r[0]) === botKey)).map((r) => ({
      t: num(r[1]), side: num(r[2]) === -1 ? 'SHORT' : 'LONG', plan: num(r[3]), filled: num(r[4]), inSlip: num(r[5]), outSlip: num(r[6]), cost: num(r[7]), flags: String(r[8] || ''), live: r[9] !== 'S' }));
    return { t: fq ? num(fq.t) : null, audit: ex ? { from: ex.fr, to: ex.to, n: num(ex.n) || 0, slip: num(ex.sl), exec: num(ex.ex), missed: num(ex.mi) || 0, missedOn: num(ex.mo) || 0,
      missedUsd: num(ex.mu), extra: num(ex.xt) || 0, extraUsd: num(ex.xu), inTicks: num(ex.es), outTicks: num(ex.xs), latency: num(ex.la), over: num(ex.sp) || 0,
      months: arr(ex.m).map((m) => ({ month: m[0], n: m[1], slip: m[2], exec: m[3], missed: m[4], missedUsd: m[5] })) } : null, checks };
  }
  function health(lite, F) {
    const L = isObj(lite) ? lite : {}, out = [];
    if (F.state === 'none') return [{ ok: null, k: 'PC report', v: 'not reached' }];
    out.push({ ok: !F.down && F.state === 'live', k: 'PC report', v: ago(F.age) });
    out.push({ ok: F.server, k: 'Bot server', v: F.server ? 'answering' : 'not answering' });
    out.push({ ok: F.nt, k: 'NinjaTrader', v: F.nt ? 'running' : 'not running' });
    out.push({ ok: F.code !== 'FEED', k: 'Price feed', v: F.code === 'FEED' ? 'stale: ' + (F.reason || '') : 'fresh' });
    if (isObj(L.rd) && L.rd.b) out.push({ ok: L.rd.s === 'bad' ? false : L.rd.s === 'warn' ? 'warn' : true, k: 'Contract roll', v: clean(L.rd.b, 90).replace(/[^.!?…]$/, '$&.') + (L.rd.f ? ' ' + clean(L.rd.f, 120) : '') });
    if (isObj(L.ck) && isObj(L.ck.need) && L.ck.need.t) out.push({ ok: 'warn', k: 'PC to-do', v: clean(L.ck.need.t, 240) });
    return out;
  }
  /** a backtest trade nobody could take: trading paused (the owner's dates; day one from 05:30 ET) or the PC off by choice */
  function offByChoice(r, pause, offDays) {
    if (!isObj(r) || !isDay(r.day)) return false;
    if (isObj(pause) && r.day >= pause.from && r.day < pause.until && (r.day > pause.from || String(r.hm || '') >= '05:30')) return true;
    return arr(offDays).indexOf(r.day) >= 0;
  }
  function missed(botKey, review, now, pause, offDays) {
    const wk = isObj(review) ? arr(review.weeks).find((w) => isObj(w) && w.current) || arr(review.weeks)[0] : null;
    const age = isObj(review) && num(review.built_t) ? now - review.built_t : null;
    if (!wk) return { has: false, age };
    const mine = (id) => { const s = slugOf(id); return s && ACCOUNTS[s] && ACCOUNTS[s].bot === botKey; };
    const tw = arr(wk.twin).filter((x) => isObj(x) && mine(x.id));
    const rows = [], offRows = [];
    for (const a of tw) for (const r of arr(a.rows)) if (isObj(r) && r.status === 'missed' && offByChoice(r, pause, offDays)) offRows.push({ id: a.id, usd: num(r.twin_usd) || 0 });
      else if (isObj(r) && (r.status === 'missed' || r.status === 'skipped')) rows.push({ acct: ACCOUNTS[slugOf(a.id)].name, day: r.day, hm: r.hm, side: String(r.side || '').toUpperCase(), twinUsd: num(r.twin_usd), text: clean(r.text, 160), status: r.status });
    const rej = botKey === 'lit' && isObj(wk.rejected) ? { n: num(wk.rejected.replay_n) || 0, why: arr(wk.rejected.why).filter(isObj).map((x) => ({ why: clean(x.why, 40), n: num(x.n) || 0, wouldR: num(x.would) })) } : null;
    return { has: true, age, label: String(wk.label || ''), expected: tw.reduce((s, a) => s + (num(a.expected) || 0), 0) - offRows.length, offN: offRows.length, matched: tw.reduce((s, a) => s + (num(a.matched) || 0), 0),
             missedN: Math.max(0, tw.reduce((s, a) => s + (num(a.missed) || 0), 0) - offRows.length), missedUsd: r2(tw.reduce((s, a) => s + (num(a.missed_usd) || 0), 0) - offRows.reduce((s, x) => s + x.usd, 0)), verdicts: tw.map((a) => { const k = offRows.filter((x) => x.id === a.id).length, m = Math.max(0, (num(a.missed) || 0) - k); return { acct: ACCOUNTS[slugOf(a.id)].name, v: k ? (num(a.matched) || 0) + ' of ' + ((num(a.expected) || 0) - k) + ' taken' + (m ? ', ' + m + ' missed' : '') + ' (' + k + ' while off by choice)' : clean(a.verdict, 80) }; }), rows, rejected: rej };
  }
  function botView(key, ctx) {
    const B = BOTS[key]; if (!B) return null;
    const accts = arr(ctx.accounts).filter((a) => a.bot === key), slugs = new Set(accts.map((a) => a.slug));
    const tr = arr(ctx.trades).filter((t) => slugs.has(t.slug));
    const lastT = tr.find((t) => !t.open) || null;
    const open = accts.filter((a) => a.position);
    const lite = ctx.lite;
    const lastSignal = key === 'lit' ? ampm(clean((accts.find((a) => a.slug === 'z50k') || {}).waiting || (isObj(lite) ? lite.model_state : ''), 160))
      : key === 'atlas' ? clean((accts.find((a) => a.slug === 'atlas') || {}).waiting, 160) : '';
    const win = (accts.find((a) => a.window) || {}).window || (key !== 'atlas' ? litWindow(ctx.now) : null);
    const today = accts.map((a) => a.today).filter((x) => x != null);
    const room = accts.map((a) => (a.room != null ? a.room : null)).filter((x) => x != null);
    const ref = key === 'lit' && isObj(ctx.file) && isObj(ctx.file.lit_ref) ? ctx.file.lit_ref : null;
    return { key, name: B.name, method: B.method, strategy: B.strategy, accounts: accts, why: why(key, ctx),
      status: { feed: ctx.feed.text, armed: accts.map((a) => ({ name: a.name, armed: a.armed })), win, lastSignal, lastSignalT: isObj(lite) ? num(lite.t) : null },
      position: open.map((a) => ({ name: a.name, ...a.position })), posKnown: accts.some((a) => a.posKnown),
      last: lastT, risk: { open: open.reduce((s, a) => s + (num(a.position.open) || 0), 0), openN: open.length, today: today.length ? r2(today.reduce((s, x) => s + x, 0)) : null,
        room: room.length ? Math.min(...room) : null, dll: accts.map((a) => ({ name: a.name, dll: a.dll, room: a.room, roomSrc: a.roomSrc })) },
      // whose setups these accounts really traded: since 11-2026 the ATLAS combo also trades Zlarior's accounts, so an account's $ is not its bot's $
      signals: ['lit', 'atlas'].map((g) => { const L = tr.filter((x) => x.sig === g && !x.open && x.usd != null); return { sig: g, n: L.length, usd: r2(L.reduce((q, x) => q + x.usd, 0)) }; }).filter((x) => x.n),
      pnl: pnl(tr, ctx.now), stats: stats(tr), freq: freq(tr, ctx.now), trades: tr.slice(0, 20), execution: execution(key, lite), health: health(lite, ctx.feed),
      missed: missed(key, ctx.review, ctx.now, ctx.pause, ctx.offDays), ref: ref ? ['h1', 'h2'].filter((k) => isObj(ref[k])).map((k) => ({ span: ref[k].from + ' to ' + ref[k].to, perWeek: num(ref[k].per_week), pf: num(ref[k].pf),
        win: num(ref[k].win_pct), perMonth: num(ref[k].per_month), dd: num(ref[k].max_dd), trades: num(ref[k].trades) })) : [],
      replayDays: new Set(arr(isObj(ctx.replay) ? ctx.replay.days : null).map((d) => isObj(d) ? d.day : null).filter(isDay)) };
  }
  function fleetBots(ctx) {
    return ['lit', 'atlas', 'rapid'].map((k) => { const v = botView(k, ctx); return { key: k, name: v.name, method: v.method, n: v.accounts.length, why: v.why, week: v.pnl.week, today: v.risk.today }; })
      .filter((b) => b.n > 0 || b.key !== 'rapid');
  }

  // ------------------------------------------------------------------------------------------------ 3.8 the MFFU center
  /** the report carries no day count: the trades on file give a floor (keep-alive days and some fills are not in it). ATLAS counts from its funding */
  const FUNDED_ON = { atlas: '2026-11-17' };
  function onFile(trs, slug) {
    const by = {}; for (const t of arr(trs)) if (t.slug === slug && !t.open && isDay(t.day) && t.usd != null && !(FUNDED_ON[slug] && t.day <= FUNDED_ON[slug])) by[t.day] = r2((by[t.day] || 0) + t.usd);
    const d = Object.keys(by); return d.length ? { days: d.length } : null;
  }
  function payout(a, now, trs) {
    const F = a.statsKnown ? null : onFile(trs, a.slug);
    if (a.stage !== 'funded') {
      const R = a.rules, need = [];
      if (a.profit != null) need.push({ ok: a.profit >= R.target, k: 'Profit target', v: usd(a.profit) + ' of ' + usd(R.target) });
      need.push(a.statsKnown ? { ok: a.stats.td >= R.min_days, k: 'Trading days', v: a.stats.td + ' of at least ' + R.min_days }
        : { ok: F && F.days >= R.min_days ? true : null, k: 'Trading days', v: F ? 'at least ' + F.days + ' (' + R.min_days + ' needed)' : 'not in the last PC report (' + R.min_days + ' needed)' });
      if (R.cons_eval && a.stats.bd && a.profit > 0) { const p = a.stats.bd.v / a.profit; need.push({ ok: p <= R.cons_eval, k: 'Best day <= ' + pct(R.cons_eval) + ' of profit', v: usd(a.stats.bd.v) + ' = ' + pct(p) }); }
      return { kind: 'eval', need, text: a.toGo > 0 ? usd(a.toGo) + ' to pass (' + usd(a.start + R.target) + ' on NinjaTrader)' : 'Target reached: MFFU reviews the pass' };
    }
    const R = a.rules, f = a.fund, first = FIRST_PAYOUT[a.plan], mx = MAX_PAYOUT[a.plan], need = [];
    const p = a.profit, cyc = f && f.cycle != null ? f.cycle : p;
    if (first && p != null) need.push({ ok: p >= first.at, k: (f && f.taken ? 'Profit' : 'First payout line'), v: usd(p) + ' of ' + usd(first.at) + ' (' + usd(R.buffer) + ' buffer + ' + usd(R.first_above) + ')' });
    if (f && f.days != null && R.cycle_days) need.push({ ok: f.days >= R.cycle_days, k: 'Traded days this cycle', v: f.days + ' of at least ' + R.cycle_days });
    if (R.cons_funded && f && f.best != null && cyc > 0) { const q = f.best / cyc; need.push({ ok: q <= R.cons_funded, k: 'Best day <= 50% of the cycle', v: usd(f.best) + ' of ' + usd(cyc) + ' = ' + pct(q) + (q > R.cons_funded ? ': ' + usd(r2(f.best / R.cons_funded - cyc)) + ' more on other days' : '') }); }
    if (!f && F && R.cycle_days) need.push({ ok: F.days >= R.cycle_days ? true : null, k: 'Traded days this cycle', v: 'at least ' + F.days + ' (' + R.cycle_days + ' needed)' });
    if (!f && R.cons_funded && p > 0) need.push({ ok: null, k: 'Best day <= 50% of the cycle', v: 'check it on your MFFU dashboard' });   // the trades on file are the bot's own book: they miss fills
    if (f && f.from) need.push({ ok: f.from <= etDate(now), k: '48 h after the first funded trade', v: 'from ' + dayText(f.from, true) });
    const ok = need.length && need.every((x) => x.ok);
    return { kind: 'funded', need, ok, taken: f ? f.taken : 0, left: R.max_payouts != null ? R.max_payouts - (f ? f.taken : 0) : null, split: R.split,
             text: ok ? 'Eligible: MFFU would allow ' + usd(first.ask) + ' (' + Math.round(R.split * 100) + '% = ' + usd(first.ask * R.split) + ' to you)' : first && p != null ? usd(Math.max(0, first.at - p)) + ' to the first payout (' + usd(first.ask) + ' at ' + usd(first.at) + ')' : 'Payout line unknown',
             plan: first && mx ? 'Plan: first ' + usd(first.ask) + ' at ' + usd(first.at) + ', then the max ' + usd(mx.ask) + ' at ' + usd(mx.at) + '; only ' + R.max_payouts + ' sim payouts, then MFFU moves you to live.' : '' };
  }
  const FEE_MATCH = { z50k: /builder 50k/i, atlas: /^atlas\b/i, z25k2: /zlarior 25k #2/i, rapid1: /rapid eod 25k #1\b/i, rapid2: /rapid eod 25k #2\b/i };
  function fees(slug, money) {
    const S = isObj(money) && isObj(money.spent) ? money.spent : null; if (!S) return { has: false };
    const re = FEE_MATCH[slug]; if (!re) return { has: true, items: [] };
    const conf = arr(S.items).filter((x) => isObj(x) && re.test(String(x.what || ''))).map((x) => ({ day: x.date, what: clean(x.what, 60), usd: num(x.usd), state: 'paid' }));
    const dr = arr(S.drafts).filter((x) => isObj(x) && re.test(String(x.what || ''))).map((x) => ({ day: x.date, what: clean(x.what, 60), usd: num(x.usd), state: 'draft' }));
    return { has: true, items: conf.concat(dr) };
  }
  function payoutsPaid(slug, money) {
    const P = isObj(money) && isObj(money.realized) ? money.realized : null; if (!P) return { has: false, items: [] };
    const nm = ACCOUNTS[slug] ? ACCOUNTS[slug].name.toLowerCase() : '';
    const items = arr(P.items).filter((x) => isObj(x) && (slugOf(x.account) === slug || (nm && String(x.account || x.note || '').toLowerCase().indexOf(nm) >= 0)))
      .map((x) => ({ day: x.date, usd: num(x.usd != null ? x.usd : x.received_usd), note: clean(x.note, 60) }));
    return { has: true, items, total: r2(items.reduce((s, x) => s + (x.usd || 0), 0)), asof: P.asof || null };
  }
  function lifecycle(a, money) {
    const ev = [];
    const f = fees(a.slug, money);
    for (const x of f.items || []) if (isDay(x.day)) ev.push({ day: x.day, what: (x.state === 'draft' ? 'Bought (draft, waiting for your yes): ' : 'Bought: ') + x.what + ' ' + usd(x.usd, false, true) });
    if (a.stats.sd) ev.push({ day: a.stats.sd, what: a.stage === 'funded' ? 'Sim funded: day one (MFFU counts it from $0)' : 'Evaluation started' });
    if (a.fund && a.fund.first) ev.push({ day: a.fund.first, what: 'First funded trade' });
    if (a.stats.bd && isDay(a.stats.bd.day)) ev.push({ day: a.stats.bd.day, what: 'Best day ' + usd(a.stats.bd.v, true) });
    if (a.stats.lt) ev.push({ day: a.stats.lt, what: 'Last traded day' });
    for (const x of payoutsPaid(a.slug, money).items) if (isDay(x.day)) ev.push({ day: x.day, what: 'Payout received ' + usd(x.usd) });
    return ev.sort((x, y) => x.day.localeCompare(y.day));
  }
  function clocks(accts, now) {
    const today = etDate(now);
    return arr(accts).filter((a) => a.clock && a.clock.hard).map((a) => ({ name: a.name, slug: a.slug, last: a.clock.last, hard: a.clock.hard, act: a.clock.act, on: a.clock.on,
      daysLeft: diffDays(a.clock.hard, today), lvl: a.clock.lvl })).sort((x, y) => x.hard.localeCompare(y.hard) || x.name.localeCompare(y.name));
  }
  /** all accounts trade NQ (MNQ micros); one signal is often copied to several accounts: the same direction at once */
  function exposure(ctx) {
    const accts = arr(ctx.accounts), open = accts.filter((a) => a.position);
    const long = open.filter((a) => a.position.side === 'LONG').reduce((s, a) => s + (a.position.qty || 0), 0);
    const short = open.filter((a) => a.position.side === 'SHORT').reduce((s, a) => s + (a.position.qty || 0), 0);
    const groups = new Map();
    for (const t of arr(ctx.trades)) { if (t.open || num(t.usd) == null) continue; const k = Math.floor(t.t / 120); const g = groups.get(k) || { t: t.t, side: t.side, accts: new Set(), usd: 0, rows: 0 }; g.accts.add(t.slug); g.usd += t.usd; g.rows += 1; groups.set(k, g); }
    const sig = [...groups.values()].sort((a, b) => b.t - a.t);
    const shared = sig.filter((g) => g.accts.size > 1);
    const worst = shared.length ? shared.reduce((m, g) => (g.usd < m.usd ? g : m)) : null;
    return { known: accts.some((a) => a.posKnown), long, short, openN: open.length, accounts: accts.length,
      signals: sig.length, shared: shared.length, maxAccts: sig.reduce((m, g) => Math.max(m, g.accts.size), 0),
      worst: worst ? { t: worst.t, side: worst.side, n: worst.accts.size, usd: r2(worst.usd) } : null,
      recent: sig.slice(0, 5).map((g) => ({ t: g.t, side: g.side, n: g.accts.size, usd: r2(g.usd), names: [...g.accts].map((s) => ACCOUNTS[s] ? ACCOUNTS[s].name : '').filter(Boolean) })) };
  }

  // ------------------------------------------------------------------------------------------------ Monte Carlo (ESTIMATE)
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  /** opts: {rs: [R per trade], riskUsd, perDay (trades a trading day), toGo (profit still needed), room (cushion now), mll, lockRel (floor stop, relative to the
   *  current profit: lock - profit), days, n, seed}. The EOD trailing floor moves up with each day's close until it stops at the lock. */
  function mc(o) {
    const rs = arr(o.rs).map(num).filter((x) => x != null), risk = num(o.riskUsd), perDay = Math.max(0, Math.min(1, num(o.perDay) || 0));
    if (rs.length < 10 || !risk || !perDay || num(o.toGo) == null || num(o.room) == null) return { ok: false, why: rs.length < 10 ? 'fewer than 10 trades to resample' : !risk ? 'no risk per trade known' : 'no target or cushion known' };
    const N = o.n || 2000, D = o.days || 60, R = rng(o.seed || 7), mll = num(o.mll) || o.room, lockRel = num(o.lockRel);
    let pass = 0, fail = 0; const daysToPass = [], ends = [];
    for (let i = 0; i < N; i += 1) {
      let p = 0, floor = -o.room, peak = floor + mll, done = 0;
      for (let d = 1; d <= D && !done; d += 1) {
        if (R() < perDay) { p += rs[Math.floor(R() * rs.length)] * risk; if (p <= floor) { fail += 1; done = -1; break; } }
        if (p >= o.toGo) { pass += 1; daysToPass.push(d); done = 1; break; }
        if (p > peak) { peak = p; floor = Math.max(floor, peak - mll); if (lockRel != null) floor = Math.min(Math.max(floor, -o.room), lockRel); }
      }
      if (!done) ends.push(p);
    }
    daysToPass.sort((a, b) => a - b);
    const q = (f) => (daysToPass.length ? daysToPass[Math.min(daysToPass.length - 1, Math.floor(f * daysToPass.length))] : null);
    return { ok: true, n: N, days: D, pass: pass / N, fail: fail / N, open: (N - pass - fail) / N, median: q(0.5), p25: q(0.25), p75: q(0.75), sample: rs.length, risk, perDay };
  }
  /** the account's Monte Carlo inputs from REAL trades: its bot's live R when there are 20+, else the bot's 2026 backtest (costs in) */
  function mcInputs(a, ctx) {
    const file = isObj(ctx.file) ? ctx.file : {};
    const bots = a.bot === 'rapid' ? ['LIT', 'ATLAS'] : [a.bot === 'atlas' ? 'ATLAS' : 'LIT'];
    const live = arr(ctx.trades).filter((t) => !t.open && num(t.r) != null && (a.bot === 'rapid' ? true : t.bot === a.bot));
    const bt = arr(file.trades).filter((r) => isObj(r) && r.src === 'backtest' && bots.indexOf(String(r.bot)) >= 0 && num(r.r) != null);
    const useLive = live.length >= 20, rs = useLive ? live.map((t) => t.r) : bt.map((r) => r.r);
    const days = new Set(bt.map((r) => r.day)), span = bt.length ? diffDays(bt.reduce((m, r) => (r.day > m ? r.day : m), bt[0].day), bt.reduce((m, r) => (r.day < m ? r.day : m), bt[0].day)) : 0;
    const tradingDays = span ? Math.max(days.size, Math.round(span * 5 / 7)) : 0;
    const sigs = new Set(bt.map((r) => r.bot + ':' + r.day));     // LIT: 1 trade a day; a day counts once per bot
    const perDay = tradingDays ? Math.min(1, sigs.size / tradingDays) : null;
    const mine = arr(ctx.trades).filter((t) => t.slug === a.slug && num(t.risk) && !t.open).map((t) => t.risk).sort((x, y) => x - y);
    const bot = arr(ctx.trades).filter((t) => t.bot === a.bot && num(t.risk) && !t.open).map((t) => t.risk).sort((x, y) => x - y);
    const med = (v) => (v.length ? v[Math.floor(v.length / 2)] : null);
    const risk = med(mine) || med(bot);
    return { rs, src: useLive ? 'live trades (' + live.length + ')' : 'the ' + bots.join(' + ') + ' 2026 backtest (' + bt.length + ' trades, costs in)', perDay, risk,
             riskSrc: med(mine) ? 'the median risk of this account\'s ' + mine.length + ' real trade' + (mine.length === 1 ? '' : 's') : med(bot) ? 'the median risk of the bot\'s real trades' : 'unknown' };
  }
  function mffuView(slug, ctx) {
    const a = arr(ctx.accounts).find((x) => x.slug === slug); if (!a) return null;
    const pay = payout(a, ctx.now, ctx.trades), fee = fees(slug, ctx.money), paid = payoutsPaid(slug, ctx.money);
    const inp = mcInputs(a, ctx);
    const goal = a.stage === 'funded' ? FIRST_PAYOUT[a.plan] : { at: a.rules.target };
    const sim = mc({ rs: inp.rs, riskUsd: inp.risk, perDay: inp.perDay, toGo: a.toGo, room: a.room, mll: a.mll, lockRel: a.profit != null ? a.rules.lock - a.profit : null, seed: 11 });
    return { account: a, payout: pay, fees: fee, paid, history: lifecycle(a, ctx.money), mc: { ...sim, inputs: inp, goal: goal ? goal.at : null },
             trades: arr(ctx.trades).filter((t) => t.slug === slug).slice(0, 12), clock: clocks([a], ctx.now)[0] || null, stats: stats(arr(ctx.trades).filter((t) => t.slug === slug)) };
  }
  function fleetMffu(ctx) {
    const A = arr(ctx.accounts), M = isObj(ctx.money) ? ctx.money : {};
    const sum = (f) => { const v = A.map(f).filter((x) => x != null); return v.length ? r2(v.reduce((s, x) => s + x, 0)) : null; };
    const spent = isObj(M.spent) ? M.spent : null, real = isObj(M.realized) ? M.realized : null;
    return { n: A.length, evals: A.filter((a) => a.stage === 'eval').length, funded: A.filter((a) => a.stage === 'funded').length,
      sim: sum((a) => a.profit), room: sum((a) => a.room), roomAllPc: A.every((a) => a.roomSrc === 'pc'),
      fees: spent ? { paid: num(spent.confirmed_total != null ? spent.confirmed_total : spent.total), draft: num(spent.draft_total) || 0, drafts: arr(spent.drafts).length } : null,
      payouts: real ? { total: num(real.total) || 0, n: num(real.n) || 0 } : null, moneyT: num(M.built), clocks: clocks(A, ctx.now), exposure: exposure(ctx),
      limit: { funded: A.filter((a) => a.stage === 'funded').length, max: 5 } };
  }

  /** everything the two pages need from the raw sources */
  function context(raw, nowS) {
    const R = isObj(raw) ? raw : {}, now = num(nowS) || Date.now() / 1000;
    for (const k of ['lite', 'trades', 'review', 'news', 'money', 'replay']) seenHidden(R[k]);
    const lite = isObj(R.lite) && (R.lite.kind === 'le-live' || R.lite.lite) ? R.lite : null;
    const last = lastReport(R.board, now), F = feed(lite, now), A = lite || Object.keys(last).length ? accounts(lite, now, { last, clocks: weekClocks(R.review, now, isObj(R.decisions) ? R.decisions.hand : null) }) : [];
    const lt = lite ? 0 : Math.max(0, ...Object.keys(last).map((k) => last[k].t || 0));   // no post, but the last real report is on the page: say that, nothing is blank
    if (lt) { F.last = lt; F.text = 'Last PC report ' + dayText(etDate(lt)) + ', ' + clock(lt); }
    return { now, lite, feed: F, accounts: A, trades: trades(lite, R.trades), file: isObj(R.trades) ? R.trades : null, review: isObj(R.review) ? R.review : null,
             news: isObj(R.news) ? R.news : null, money: isObj(R.money) ? R.money : null, replay: isObj(R.replay) ? R.replay : null,
             ages: { trades: isObj(R.trades) && isObj(R.trades.upto) ? R.trades.upto : null, review: isObj(R.review) && num(R.review.built_t) ? now - R.review.built_t : null,
                     money: isObj(R.money) && num(R.money.built) ? now - R.money.built : null } };
  }

  const api = { ampm, SLUG, NOT_BOUGHT, ACCOUNTS, ORDER, BOTS, RULES, FIRST_PAYOUT, MAX_PAYOUT, RULE_HISTORY, RULES_CHECKED, slugOf, clean, usd, tone, pct, ago, when, clock, dayText, etDate,
                tradingDay, diffDays, weekStart, feed, accounts, trades, explain, stats, freq, pnl, newsAhead, litWindow, why, botView, fleetBots, payout, fees, payoutsPaid,
                lifecycle, clocks, exposure, paperPost, lastReport, weekClocks, realPost, mc, mcInputs, mffuView, fleetMffu, context, floorFromCloses, hide, hidden };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.HQ_CORE = api;
})(typeof window !== 'undefined' ? window : globalThis);
