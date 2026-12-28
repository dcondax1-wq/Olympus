// q-accounts 12-26: the account pages against their source files (no network, no browser). node tests/test_w26_q_accounts.mjs
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), W = join(ROOT, 'tools', 'web_public'), req = createRequire(import.meta.url);
const J = (...p) => JSON.parse(readFileSync(join(...p), 'utf8')), rd = (...p) => readFileSync(join(W, ...p), 'utf8');
let bad = 0; const check = (t, ok, got) => { if (!ok) bad++; console.log(`[${ok ? 'PASS' : 'FAIL'}] ${t}` + (ok ? '' : '  -> ' + JSON.stringify(got))); };
// 12-28: the moment these files were written (a fixed Dec 26 read today's fills as "in the future" and failed)
const NOW = Math.max(Date.parse('2026-12-26T22:00:00Z') / 1000, J(W, 'nq', 'week_review.json').built_t || 0, ...J(W, 'board', 'board.json').accounts.map((a) => a.src_t || 0)) + 60;
const PAUSE = { pause: { from: '2026-12-22', until: '2027-01-05', keepalive: true } }, OFF = { days: ['2026-12-23'] };

// week review: choice is not a miss, the total is the sum of the days, balances from the real report
const C = req(join(W, 'nq', 'weekcore.js'));
const doc = () => ({ weeks: [{ key: 'k', current: true, headline: '5 live trades: 0 won, 5 lost, -$468 net across the accounts.', days: [{ d: '2026-12-22' }], totals: { n: 5, usd: -468.5, missed: 3, twin_trades: 4 },
  accounts: [{ id: 'z50k', now: { balance: 50012.34 } }, { id: 'atlas25', now: { profit: 1 } }],
  twin: [{ id: 'z50k', expected: 4, matched: 1, missed: 3, rows: [{ day: '2026-12-22', hm: '04:10', status: 'missed', twin_usd: -257, text: 'x; audit says missed.' }, { day: '2026-12-22', hm: '10:15', status: 'missed', twin_usd: 494 }, { day: '2026-12-23', hm: '03:16', status: 'missed', twin_usd: 1.8 }] }],
  grade: { letter: 'C', say: 'A trade the backtest took was missed: fix the cause.', rows: [{ k: 'Bot = backtest', v: '1 of 4 taken', t: '' }, { k: 'Armed + 7-day clock', v: 'check the clocks / arming', t: 'the bots must be armed.' }, { k: 'Setups', v: '', t: 'LIT aims for 2-4 a week. ' }] } }] });
const board = { accounts: [{ pc: ['mffu50k_eval', 'lit'], balance: 51238, room: 1158.9, to_pass: 1762, stage: 'eval', src_t: 1 }, { pc: ['atlas'], balance: 25429, room: 546.04, stage: 'funded', src_t: 1 }] };
const w = C.honest(doc(), PAUSE, OFF, board).weeks[0], a = w.twin[0];
check('week: a trade after the pause began, or on a day the PC was off by choice, is not a miss; one before it still is', a.missed === 1 && a.off === 2 && w.totals.missed === 1 && a.rows[0].status === 'missed' && a.rows[1].status === 'off', a);
check('week: the headline is the sum of the days (-$297 and -$172 = -$469), as the big number', /-\$469 net/.test(w.headline) && C.hero(w).big === '-$469', w.headline);
check("week: the 50K's card shows NinjaTrader's $51,238, never the stopped bot's paper $50,012; ATLAS $429 and $921 to go", w.accounts[0].now.balance === 51238 && w.accounts[1].now.profit === 429 && w.accounts[1].now.to_target === 921, w.accounts);
check('week: while trading is off no line asks to arm, chase a miss or trade more', !/\barm(ed|ing)?\b|fix the cause|aims for/i.test(JSON.stringify(w.grade)), w.grade);
check('week: with none of the side files the page is left alone', C.honest(doc(), null, null, null).weeks[0].totals.missed === 3);

// MFFU: the payout conditions from the trades on file
const M = req(join(W, 'business', 'mffumodel.js')), file = J(W, 'trading', 'trades.json'), plan = J(W, 'business', 'accounts.json');
const f = M.fromTrades(plan, file).accounts.find((x) => x.key === 'atlas').funded, rows = file.trades.filter((r) => r.src === 'live' && r.ak === 'atlas25f' && r.day > '2026-11-17');
const by = {}; rows.forEach((r) => { by[r.day] = (by[r.day] || 0) + r.usd; });
check('mffu: ATLAS funded: first trade and traded days = the trades on file, the best day is unknown (the file is the bot\'s book and misses fills), not "0 of 2" and "no funded trade yet"', f.cycle_days === Object.keys(by).length && f.first_trade === Object.keys(by).sort()[0] && f.best_day === null, f);
{ const d2 = file.trades.find((r) => r.id === 'live.atlas25f.2026-12-02_0230_long_macd'); check("trades: ATLAS's Dec 2 row carries the account's own result (about -$1), never the bot's wrong +$676.20; the signal's own R stays beside it", d2.usd === -1 && d2.k === 'BE' && d2.sr === 7.77, d2); }
{ const H = req(join(W, 'trading', 'healthcore.js')), d2 = H.liveTrades(file, 'atlas').find((t) => t.day === '2026-12-02'); check('bot health judges the signal (Dec 2 won +7.77R), not the account whose stop was moved by hand', d2 && d2.r === 7.77 && d2.usd === -1, d2); }
const PC = req(join(W, 'business', 'payoutcoach.js')), c = PC.coach({ ...f, balance: 429, cycle_start_balance: 25000 }, 'builder25k', '2026-12-26');
check('mffu: $921 to the first payout at $1,350; a best day MFFU would count (say $700) still moves it', c.need_more === 921 && PC.coach({ ...f, best_day: 700, balance: 429, cycle_start_balance: 25000 }, 'builder25k', '2026-12-26').need_more === 971, c.need_more);
{ const F = req(join(W, 'pc_feed.js')), fd = (bd, pn) => F.trueBest({ mf: { a: [{ id: 'atlas', f: { bd, pn } }] } }).mf.a[0].f.bd; check("live feed: the tracker's $676 is taken out, any other best day stays", fd(676.2, 0) === null && fd(514.18, 0) === 514.18 && fd(676.2, 1) === 676.2, [fd(676.2, 0), fd(514.18, 0)]); }
const V = req(join(W, 'business', 'moneyview.js')), g = V.gauge({ payout: { buffer: 1100, pay_min: 250, pay_max: 1000 }, money: { balance: 429 } }, {});
check("mffu: the bar runs to the FIRST payout ($250 at $1,350), $921 to go", g.goal === 1350 && g.text === '$921 to the $250 payout', g);
const g2 = V.gauge({ payout: { buffer: 1100, pay_min: 250, pay_max: 1000, coach: { payouts_n: 1, plan_line: 2100 } }, money: { balance: 429 } }, {});
check('mffu: after payout 1 it runs to the max request ($1,000 at $2,100)', g2.goal === 2100 && /\$1,000 payout/.test(g2.text), g2);

// P&L calendar + payouts + journal
globalThis.window = globalThis; globalThis.document = { getElementById: () => null, readyState: 'complete', addEventListener() {}, createElement: () => ({}) }; globalThis.addEventListener ||= () => {};
const P = await import(pathToFileURL(join(W, 'nq', 'pnlcal.js')).href).catch((e) => ({ e: String(e) }));
if (P.withHistory) {
  const H = P.withHistory([], file), sum = H.reduce((s, x) => s + [...x.days.values()].reduce((q, d) => q + d.usd, 0), 0), want = file.trades.filter((r) => r.src === 'live').reduce((s, r) => s + r.usd, 0);
  check(`calendar: every live fill on file is on it, once ($${sum.toFixed(2)})`, Math.abs(sum - want) < 0.05, [sum, want]);
  const day = [...H[0].days.keys()][0], had = [{ id: H[0].id, name: 'x', days: new Map([[day, { usd: 1, n: 1, ka: 0, trades: [] }]]) }];
  check("calendar: a day the PC's own post holds is never counted twice", P.withHistory(had, file)[0].days.get(day).usd === 1);
} else check('calendar module loads', false, P.e);
const PS = await import(pathToFileURL(join(W, 'nq', 'payoutscore.js')).href), of = PS.onFile(file, '2026-11-17');
check('payouts: days on file match the MFFU page, and no best day is claimed from the file', of.days === f.cycle_days && !('best_day' in of) && !('need' in of), of);
check('payouts and MFFU: the best day is sent to the MFFU dashboard', /check that on your MFFU dashboard/.test(rd('nq', 'payouts.js')) && /check it on your MFFU dashboard/.test(rd('business', 'mffucenter.js')));
const JC = await import(pathToFileURL(join(W, 'journal', 'journalcore.js')).href), jt = JC.liveTrades(file, []), sum22 = rows.length && file.trades.filter((r) => r.src === 'live' && r.day === '2026-12-22').reduce((s, r) => s + r.usd, 0);
check('journal: one card per signal with the $ of every account added up', jt.length < file.trades.filter((r) => r.src === 'live').length && Math.abs((jt.find((x) => x.day === '2026-12-22') || {}).usd - sum22) < 0.6, [jt[0], sum22]);

// Bots: misses while off by choice
const HQ = req(join(W, 'renaissance', 'hqcore.js')); const ctx = HQ.context({ board: J(W, 'board', 'board.json'), review: J(W, 'nq', 'week_review.json'), trades: file }, NOW);
const v0 = HQ.botView('lit', ctx), v1 = HQ.botView('lit', { ...ctx, pause: PAUSE.pause, offDays: OFF.days });
check('bots: the pause takes its trades off the missed count; without the dates nothing changes', v1.missed.missedN + v1.missed.offN === v0.missed.missedN && v1.missed.expected + v1.missed.offN === v0.missed.expected, [v0.missed.missedN, v1.missed.missedN]);
check("bots: the $ by setup adds up to the accounts' $", Math.abs(v0.signals.reduce((s, x) => s + x.usd, 0) - ctx.trades.filter((t) => ['z50k', 'z25k2'].includes(t.slug) && t.usd != null).reduce((s, t) => s + t.usd, 0)) < 0.02, v0.signals);
check('accounts: with the PC silent the pause still holds every forecast (trading_state.json)', /pauseLabel\(S\.tstate/.test(rd('nq', 'accounts.js')) && J(W, 'renaissance', 'trading_state.json').pause.until === J(ROOT, 'trading_off.json').until, J(W, 'renaissance', 'trading_state.json').pause.until);
{ const { money } = await import(pathToFileURL(join(W, 'journal', 'journalcore.js')).href);
  check('journal: the week reads -$469 like the week page (-468.5 is not -$468); a cent reads $0', money(-468.5) === '-$469' && money(468.5) === '+$469' && money(-0.2) === '$0', [money(-468.5)]); }
{ const src = rd('business', 'mffu.js'), wc = Function('X', src.match(/const CLOCK = [\s\S]*?\n  function weekClock[\s\S]*?\n  \}/)[0] + '\nreturn weekClock;')({ dayText: (d) => d });
  const A = ['zlarior', 'atlas', 'rapid1', 'rapid2', 'fresh25'].map((key) => ({ key, rules: [{ key: 'idle', state: 'info', text: '' }] })), wk = JSON.parse(rd('nq', 'week_review.json'));
  wc(A, wk, '2026-12-26'); const clock = wk.weeks[0].clock;
  check('MFFU accounts: the 7-day rule names each last fill and last day from the week file, on all 5 accounts', !clock || clock.length < 5 || clock[0].last_fill > '2026-12-22' || A.every((a) => /^Last fill 2026-12-2[12]/.test(a.rules[0].text)) && A[1].rules[0].state === 'close' && A[0].rules[0].state === 'ok', A.map((a) => a.rules[0])); }
{ const e = JSON.parse(rd('edge.json')).bots.lit, j = rd('journal', 'edge.js'); check('edge page: the last 40 sessions (../edge.json) stand beside the 2026 numbers', Number.isFinite(e.usd_month) && /getJSON\('\.\.\/edge\.json'\)/.test(j) && /over the last \$\{n4\.sessions\} sessions/.test(j), e); }
{ const H = req(join(W, 'renaissance', 'hqcore.js')), raw = { trades: JSON.parse(rd('trading', 'trades.json')), board: JSON.parse(rd('board', 'board.json')) }, api = H.context ? H : globalThis.HQC || H;
  const c = api.context(raw, NOW), v = (k) => { const m = api.mffuView(k, c); return m && m.payout ? m.payout.need : null; }, at = v('atlas'), r1 = v('rapid1');
  check('MFFU center: a day count the report does not carry is never "0 of at least 4"; ATLAS shows its 50% best-day rule', !!at && !!r1 && !r1.some((x) => /^0 of/.test(x.v)) && r1.some((x) => /^at least \d+ \(4 needed\)$/.test(x.v)) && at.some((x) => /50%/.test(x.k) && /check it on your MFFU dashboard/.test(x.v)) && !/1,352|676/.test(JSON.stringify(at)), [at, r1]); }
{ const g = rd('nq', 'accounts_gauge.js'), w = { module: { exports: {} }, HQ_CORE: req(join(W, 'renaissance', 'hqcore.js')) }; w.window = w; w.globalThis = w; (new Function('module', 'exports', 'window', 'globalThis', 'self', g))(w.module, w.module.exports, w, w, w);
  const G = w.ACCT_GAUGE || w.module.exports, H = req(join(W, 'renaissance', 'hqcore.js')), n = NOW;
  const c = H.context({ trades: JSON.parse(rd('trading', 'trades.json')), board: JSON.parse(rd('board', 'board.json')), review: JSON.parse(rd('nq', 'week_review.json')) }, n), L = G.lead(c.accounts, n);
  check('the 7-day line says the keep-alive does it, not him', /trade by [A-Z][a-z]{2}\s[A-Z][a-z]{2}\s\d+/.test(L.t) && /The keep-alive places it \(1 MNQ\).*nothing for you to trade/.test(L.s), L); }
console.log(bad ? `\n${bad} FAILED` : '\nall passed'); process.exit(bad ? 1 : 0);
