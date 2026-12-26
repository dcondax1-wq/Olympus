// JARVIS phase 2, "connected to everything" (tools/web_public/jarvis/connect.js): node, no browser.
//   node tests/test_jarvis_connect.mjs        (from the repo root)
// Real hub / plan files on disk (the expected words come from each file, so a nightly rebuild is not a red) + made-up edge cases
// (a missing file, an old date, an ' ET' date, an empty / locked Personal card, no Google copy), the question rules (every BANK question
// of tests/test_jarvis_answers.py, biz.js's owner phrasings and the chain test's questions stay with their modules), the private flags,
// the source + age line, the links (current pages that exist, never an old screen: tests/test_no_old_nav.py's rule), no owner name /
// email / account id, the once-a-minute file cache and a scan of the module's code. Prints PASS/FAIL per check and "N/M passed".
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..');
const WEB = path.join(REPO, 'tools', 'web_public');
const SRC = path.join(WEB, 'jarvis', 'connect.js');
const SITE = pathToFileURL(WEB + path.sep).href;

let pass = 0, fail = 0;
function ok(cond, name, detail) {
  if (cond) { pass++; console.log('PASS ' + name); return; }
  fail++;
  const d = detail === undefined ? '' : '  -> ' + (typeof detail === 'string' ? detail : JSON.stringify(detail)).slice(0, 700);
  console.log('FAIL ' + name + d);
}

const M = await import(pathToFileURL(SRC).href);
const { createConnect, match, dname } = M;

/* helpers */
const J = (p) => JSON.parse(fs.readFileSync(path.join(WEB, p), 'utf8'));
const mkStore = (init) => {
  const m = new Map(Object.entries(init || {}).map(([k, v]) => [k, typeof v === 'string' ? v : JSON.stringify(v)]));
  return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) };
};
const etYmd = (ms) => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(ms));
const fmt = (x, d) => Number(x).toLocaleString('en-US', { maximumFractionDigits: d == null ? 2 : d });
const ALL = [];                       // every reply this test gets (the sweep checks at the end)
const NONE = Object.freeze({ text: '', say: '', links: [], intent: '(null)', from: '', private: null, nodata: null });
const keep = (r) => { if (r) ALL.push(r); return r || NONE; };   // a null answer fails its check instead of crashing the run

/* ================================================================== A. the API */
ok(typeof createConnect === 'function' && M.default === createConnect, 'API: createConnect exported (named + default)');
const calls = {};
const disk = async (p) => { calls[p] = (calls[p] || 0) + 1; try { return JSON.parse(fs.readFileSync(path.join(WEB, p), 'utf8')); } catch (_) { return null; } };
const NOW = Date.parse(J('nq/hubs/crawler.json').asof) + 18 * 3600e3;   // the morning after the newest file: the files read as fresh
const TODAY = etYmd(NOW);
const R = createConnect({ getJSON: disk, storage: mkStore(), now: () => NOW, model: async () => null, botName: 'Zlarior' });
ok(['match', 'ask', 'facts'].every((k) => typeof R[k] === 'function'), 'API: an instance has match(q) / ask(q) / facts(o)');
ok(match('') === null && match(null) === null && R.match('   ') === null && (await R.ask('')) === null, 'API: an empty question -> null (match and ask)');
ok((await R.ask('blorp zzz qqq')) === null && (await R.ask('how are my accounts')) === null, 'API: ask() -> null for a question that is not about the new parts');

/* ================================================================== B. the questions it takes */
const POS = [
  ["what's the day plan", 'c_dayplan'], ['how big a day is expected', 'c_dayplan'], ['will the overnight high get taken', 'c_dayplan'], ['gap fill odds', 'c_dayplan'],
  ['how did the brain do yesterday', 'c_grade'], ['how accurate are the forecasts', 'c_grade'],
  ['gamma levels', 'c_gamma'], ['what is the dix', 'c_gamma'],
  ['next earnings that move NQ', 'c_earnings'], ['when does nvidia report', 'c_earnings'],
  ["what's the yield curve doing", 'c_rates'], ['when is the next Fed', 'c_rates'], ['what is the 10 year yield', 'c_rates'],
  ['liquidity levels', 'c_liquidity'], ['where are the stop pools', 'c_liquidity'],
  ['twin days', 'c_twins'], ['have we seen this before', 'c_twins'],
  ['what did the spiders find', 'c_scout'], ['any Fed speak', 'c_scout'], ['latest filings', 'c_scout'], ["what's new from the Treasury", 'c_scout'],
  ['before the bell', 'c_bell'], ['overnight move', 'c_bell'], ['what to know before the open', 'c_bell'],
  ['when must the Rapids trade', 'c_clock'], ['last day to trade', 'c_clock'], ['7-day clock', 'c_clock'], ['keep-alive', 'c_clock'], ['when does atlas need to trade', 'c_clock'],
  ["what's the money plan", 'c_plan'], ['pass chances', 'c_plan'], ['how much this month', 'c_plan'], ['next payout in the plan', 'c_plan'],
  ['when do I work next', 'c_work'], ['do I work tomorrow', 'c_work'], ['what bills are due', 'c_bills'], ['any birthdays coming', 'c_dates'],
  ['when does my licence expire', 'c_dates'], ['where did I put my passport', 'c_personal'],
  ["what's on my Google calendar", 'c_gcal'], ['next meeting', 'c_gcal'], ['any unread emails', 'c_gmail'],
  ['data hubs status', 'c_hubs'], ['what does the order flow say', 'c_orderflow'], ['trend or rotation today', 'c_intermarket'], ['what is the vix', 'c_intermarket'],
  ['setup quality today', 'c_edge'], ['how much does nq move on cpi', 'c_news'], ['next big one', 'c_news'],
];
for (const [q, id] of POS) ok(match(q) === id, `match "${q}" -> ${id}`, match(q));

/* ================================================================== C. the questions it leaves to the other modules */
const py = fs.readFileSync(path.join(REPO, 'tests', 'test_jarvis_answers.py'), 'utf8');
const block = (py.split('\nBANK = [')[1] || '').split('\n]\n')[0];
const BANK = []; { const rx = /\(\s*"([^"]+)",\s*"((?:[^"\\]|\\.)*)"/g; let m; while ((m = rx.exec(block))) BANK.push([m[1], m[2].replace(/\\(.)/g, '$1')]); }
const KEPT = {};                       // BANK overlaps kept on purpose (id -> why): none
const bankHits = BANK.filter(([id, q]) => match(q) && !KEPT[id]).map(([id, q]) => `${id} "${q}" -> ${match(q)}`);
ok(BANK.length >= 150 && BANK.length === (block.match(/^\s*\("/gm) || []).length, `BANK: all ${BANK.length} questions of test_jarvis_answers.py parsed`);
ok(!bankHits.length, `BANK: none of the ${BANK.length} answers.js questions is taken (answers.js keeps them)`, bankHits);
const BIZ = ['How are my accounts?', 'Is ATLAS in a trade?', 'How much room does Zlarior have?', 'When is my first payout?', 'What did the bots do today?',
  "What's on the news today?", 'What should I do today?', "How's Kalshi?", 'account balances', 'how am I doing', 'how is zlarior', 'money status', 'any trades open',
  'atlas drawdown', 'when do I get paid', 'payday?', 'can I ask for a payout', 'how much more until a payout', 'how much did I make today', "today's trades", 'recap',
  'any cpi this week', 'economic calendar', 'big releases', 'my to-do list', 'kalshi today', 'is the pc ok', 'is the bot running', 'is ninjatrader connected',
  'what do you recommend', 'decide card', 'how much for taxes', 'how did yesterday go', 'daily review', 'when do the bots trade', 'is the window open', 'trading hours',
  'how much will I make a month', 'monthly income', 'how far to pass', 'when will zlarior pass', 'how much left to pass the 25k', 'is the edge ok', 'is zlarior still working',
  'edge health', 'is everything ok', 'and yesterday?', 'why?', 'what about atlas?', 'open it', 'explain the strategy', 'how far to target', 'hide my balance'];
const bizHits = BIZ.filter((q) => match(q)).map((q) => `"${q}" -> ${match(q)}`);
ok(!bizHits.length, `biz.js: none of its ${BIZ.length} owner phrasings is taken`, bizHits);
const CHAIN = ["what's on today", 'a brain question', 'a mystery question', 'anything', 'broken key test', 'give me a smart answer', 'is atlas ok on zenith',
  'javascript link please', 'my calendar this week', 'open the planner', 'what did we test about vwap', 'what do you think about my accounts', 'what is 12 times 7',
  'when is my first payout', 'why is this a mystery'];
ok(!CHAIN.filter((q) => match(q)).length, 'chain: none of test_jarvis_chain.mjs\'s questions is taken', CHAIN.filter((q) => match(q)));
const NEG = ['what is the 7 day rule', 'where is the order flow', 'where is the market brain', 'when is FOMC', 'when is CPI', "today's plan", "what's my plan today",
  'what is liquidity', 'explain the sweep', 'brain view', 'connect the smart brain', 'how much did I make this month', 'how many calls a day should I make',
  'is the bot working', 'how does the strategy work', 'what is on my calendar', 'what are my agency earnings'];
ok(!NEG.filter((q) => match(q)).length, 'near misses stay with the other modules (7 day RULE, where is a page, when is FOMC/CPI, the Planner, the smart brain, P&L so far)', NEG.filter((q) => match(q)).map((q) => `${q} -> ${match(q)}`));
const GUARD = ['add a bill for rent', 'remind me to check the day plan', 'I traded today', 'delete my shift', 'set the keep-alive on', 'update the money plan', 'I paid the phone bill', 'note that the fed meets tuesday'];
ok(!GUARD.filter((q) => match(q)).length, 'changes and statements are never taken (this module only reads)', GUARD.filter((q) => match(q)));

/* ================================================================== D. the real files on disk */
const D = J('nq/hubs/dayplan.json');
let r = keep(await R.ask("what's the day plan"));
ok(r && r.intent === 'c_dayplan' && r.text.includes(String(D.headline).slice(0, 40)) && /^Day plan \(NQ futures model\) · .* ET/.test(r.from) && r.private === false && r.links[0].href === SITE + 'nq/market.html',
  'day plan: the file\'s headline, its source + ET time, Market Brain link', r);
const rng = (D.today || []).find((x) => x.k === 'NY RTH range');
r = keep(await R.ask('how big a day is expected'));
ok(rng && r.text.includes(String(rng.v).slice(0, 18)) && /not a promise/.test(r.text), 'day plan: "how big a day" -> the NY range row', r && r.text);

const G = J('nq/hubs/today_grade.json'), S = J('nq/hubs/scores.json');
r = keep(await R.ask('how did the brain do yesterday'));
ok(r.text.includes(`called ${G.right} of ${G.calls} right`) && r.text.includes(`${S.right} of ${S.calls} right`) && r.links[0].href === SITE + 'nq/market.html#gradeCard' && /^Market brain grades/.test(r.from),
  'grade: the day\'s calls + the running record from today_grade.json / scores.json', r.text);

const GM = J('nq/hubs/gamma.json');
r = keep(await R.ask('gamma levels'));
ok(/no price levels/.test(r.text) && r.text.includes((GM.last.gex > 0 ? '+' : GM.last.gex < 0 ? '-' : '') + fmt(Math.abs(GM.last.gex))) && r.text.includes(GM.last.gex >= 0 ? 'positive' : 'negative')
  && /^Gamma \(SqueezeMetrics free GEX file\) · data to /.test(r.from), 'gamma: the last GEX with its sign, "no price levels" when levels are asked, date-only file -> "data to"', r);

const LQ = J('nq/hubs/liquidity.json'), up1 = LQ.levels.filter((l) => l.side === 'above').sort((a, b) => a.price - b.price)[0];
r = keep(await R.ask('liquidity levels'));
ok(r.text.includes(fmt(up1.price)) && r.text.includes(`touch ${Math.round(up1.p_touch * 100)}%`) && /coin flip/.test(r.text), 'liquidity: the nearest level above with its touch chance, never a promise', r.text);
r = keep(await R.ask("what's the draw on liquidity"));
ok(r.intent === 'c_liquidity' && r.text.includes(String(LQ.headline).slice(0, 30)), 'liquidity: the map\'s headline', r.text);

const OF = J('nq/hubs/orderflow.json');
r = keep(await R.ask('what does the order flow say'));
ok(r.text.includes(String(OF.headline).slice(0, 30)) && /^Order-flow brain/.test(r.from), 'order flow: the last full session\'s read', r);

const IM = J('nq/hubs/intermarket.json'), vix = IM.today.find((x) => x.k === 'VIX');
r = keep(await R.ask('what is the vix'));
ok(vix && /VIX: \d+\.\d\d \((close of )?\w+ \w+ \d+\)|VIX: \d.*\(\w+ \w+ \d+\)/.test(r.text) && r.text.includes(String(IM.headline).slice(0, 25)), 'cross-market: the VIX row + the regime headline', r.text);

const TD = J('nq/hubs/twin_days.json');
r = keep(await R.ask('twin days'));
ok(r.text.includes(TD.verdict.say) && /context only/.test(r.text) && /^Twin days \(NQ futures 15m bars\)/.test(r.from), 'twins: the twin days\' verdict + their own hit rate', r.text);

const ED = J('nq/hubs/edge.json');
r = keep(await R.ask('setup quality today'));
ok(r.text.includes(ED.status || 'watch only') && /Never change size/.test(r.text) && !/\bLIT\b/.test(r.text), 'edge: watch only, never a size change, the bot by its name', r.text);

const NW = J('nq/hubs/news.json'), cpi = NW.stats.find((x) => /^CPI: median first move/.test(x.k));
r = keep(await R.ask('next big one'));
ok(/Next big one: .*\d{1,2}:\d{2} (AM|PM) ET/.test(r.text) && /direction/.test(r.text), 'news: the next big release with its ET time, size not direction', r.text);
r = keep(await R.ask('how much does nq move on cpi'));
ok(cpi && r.text.includes(`CPI (${cpi.n} releases)`) && r.text.includes(String(cpi.v).slice(0, 20)), 'news: the CPI reaction study', r.text);

const ER = J('nq/hubs/earnings.json'), upE = ER.cos.filter((c) => c.next && c.next >= TODAY).sort((a, b) => a.next.localeCompare(b.next))[0];
r = keep(await R.ask('next earnings that move NQ'));
ok(upE && r.text.includes(upE.name) && r.text.includes(dname(upE.next, TODAY)) && r.text.includes(`last ${ER.summary.prints} reports`), 'earnings: the next big-tech report + NQ\'s move after them', r.text);
const nv = ER.cos.find((c) => c.tick === 'NVDA');
r = keep(await R.ask('when does nvidia report'));
ok(nv && r.text.includes(nv.name) && r.text.includes(`last ${nv.prints} reports`) && (!nv.next || r.text.includes(dname(nv.next, TODAY))), 'earnings: one company\'s next report and its record', r.text);

const RT = J('nq/hubs/rates.json');
r = keep(await R.ask("what's the yield curve doing"));
ok(r.text.includes(`10-year ${fmt(RT.summary.y10)}%`) && r.text.includes(RT.summary.inverted ? 'INVERTED' : 'not inverted') && /^Rates & Fed/.test(r.from), 'rates: the curve from rates.json', r.text);
r = keep(await R.ask('when is the next Fed'));
ok(r.text.includes(dname(RT.fomc.next, TODAY)) && /2:00 PM ET/.test(r.text) && r.links[0].href === SITE + 'renaissance/hubs/rates.html', 'rates: the next Fed decision + NQ on Fed afternoons', r.text);

const CR = J('nq/hubs/crawler.json');
r = keep(await R.ask('what did the spiders find'));
ok(r.text.includes(`${CR.learned.obs} facts`) && /^Scout memory · updated /.test(r.from), 'scout: what the spiders\' memory holds, "updated" time', r);
r = keep(await R.ask('any Fed speak'));
ok(/^Fed speak|No Fed speeches/.test(r.text) && !/https?:|www\./.test(r.text), 'scout: Fed speak without any web address', r.text);
const newest = CR.docs.filter((d) => d.filed).sort((a, b) => b.filed.localeCompare(a.filed))[0];
r = keep(await R.ask('latest filings'));
ok(newest && r.text.includes(newest.short), 'scout: the newest filing first', r.text);
r = keep(await R.ask("what's new from the Treasury"));
ok(/Treasury/.test(r.text) && !/https?:/.test(r.text), 'scout: the Treasury facts', r.text);

const BL = J('nq/hubs/bell.json');
r = keep(await R.ask('before the bell'));
ok(r.text.includes(`${BL.overnight.pts > 0 ? '+' : BL.overnight.pts < 0 ? '-' : ''}${fmt(Math.abs(BL.overnight.pts), 0)} pts`) && r.links[0].href === SITE + 'renaissance/data.html#dtBell'
  && /^Before the bell/.test(r.from), 'bell: the overnight NQ move from bell.json, Data\'s Before-the-bell card', r.text);

const IX = J('nq/hubs/index.json');
r = keep(await R.ask('data hubs status'));
ok(r.text.includes(`${IX.hubs.length} Market Brain hubs`) && /^Data hubs nightly run/.test(r.from), 'hubs: the nightly run and its hubs', r.text);

/* 12-26: while trading is on hold the plan (made with both bots trading) is not quoted at all: what is left, the goals file's odds, the ATLAS-only month */
const PL = J('business/plan.json'), H2 = PL.rows.H2, Z = H2.accounts.Z50, HELD = Date.parse('2026-12-26T18:00:00Z');
const planAs = (o) => async (p) => (p === 'business/plan.json' ? { ...(await disk(p)), ...o } : p === 'business/goals.json' ? { ...(await disk(p)), hold: o.hold } : disk(p));
const RH = createConnect({ getJSON: planAs({ date: '2026-12-18', hold: { until: '2027-01-05' } }), storage: mkStore(), now: () => HELD, model: async () => null, botName: 'Zlarior' }), AO = J('business/atlas_only.json').rows;
for (const q of ['pass chances', "what's the money plan", 'how much this month', 'next payout in the plan']) {
  r = keep(await RH.ask(q));
  ok(/^Trading is paused until Tue Jan 5/.test(r.text) && !r.text.includes('$' + fmt(Math.round(H2.fleet.four.cash_m), 0)) && !/simulated runs|likely ~|First payout ~/.test(r.text), `plan on hold: "${q}" quotes no old date or $`, r.text);
}
r = keep(await RH.ask("what's the money plan"));
ok(r.text.includes(`$${fmt(AO.H2.usd_month, 0)} a month on average`) && r.text.includes(`nearer $${fmt(Math.round(AO.H2.p50_6m / 6), 0)}`), 'plan on hold: the ATLAS-only month, average and typical', r.text);
/* the hold is over and a newer plan exists: it is quoted again by itself */
const NOWP = Date.parse('2027-01-07T15:00:00Z'), newPlan = planAs({ date: '2027-01-06', hold: undefined }), RP = createConnect({ getJSON: newPlan, storage: mkStore(), now: () => NOWP, model: async () => null, botName: 'Zlarior' });
r = keep(await RP.ask('pass chances'));
ok(r.text.includes(`${PL.names.Z50} ${fmt(Z.eval.p60, 0)}%`) && /simulated runs/.test(r.text) && /not a promise/.test(r.text) && /^Money plan/.test(r.from), 'plan: pass chances from plan.json (an estimate, said so)', r.text);
r = keep(await RP.ask("what's the money plan"));
ok(r.text.includes('$' + fmt(Math.round(H2.fleet.four.cash_m), 0)) && r.text.includes('$' + fmt(Math.round(H2.fleet.four.net_m), 0)), 'plan: $ a month (and after the tax pot)', r.text);
const mrow = H2.fleet.four.months.find((x) => x.month === etYmd(NOWP).slice(0, 7));
r = keep(await RP.ask('how much this month'));
ok(mrow ? r.text.includes('$' + fmt(Math.round(mrow.cash_mean), 0)) && /how much did I make this month/.test(r.text) : /no row for this month/.test(r.text), 'plan: this month\'s row + where the real P&L is', r.text);
r = keep(await RP.ask('next payout in the plan'));
const firstK = ['A25', 'N25', 'Z50', 'R25'].filter((k) => H2.accounts[k] && H2.accounts[k].first_pay).sort((a, b) => H2.accounts[a].first_pay.localeCompare(H2.accounts[b].first_pay))[0];
ok(firstK && r.text.includes('$' + fmt(Math.round(H2.accounts[firstK].first_pay_usd), 0)) && r.text.includes(PL.names[firstK]), 'plan: the first payout with its $ and account', r.text);
const RREF = createConnect({ getJSON: newPlan, storage: mkStore({ 'plan.mkt': 'REF' }), now: () => NOWP, model: async () => null });
r = keep(await RREF.ask('pass chances'));
ok(/2021-25-like market \(bad\)/.test(r.text) && r.text.includes(`${PL.names.Z50} ${fmt(PL.rows.REF.accounts.Z50.eval.p60, 0)}%`), 'plan: the market the owner picked on the Money plan page (plan.mkt)', r.text);

/* ================================================================== E. missing, old and odd files */
const NOW_S = Date.parse('2026-12-20T15:00:00Z');   // Sun Dec 20, 10:00 AM ET
const FIX = {
  'nq/hubs/dayplan.json': { asof: '2026-12-08T09:25:00-05:00', headline: 'Tue 8 Dec NY: expect a ~400-pt day.', today: [{ k: 'NY RTH range', v: '400 pts ($800/MNQ)', why: 'test' }], plan: { day: '2026-12-08' } },
  'nq/hubs/news.json': { asof: '2026-12-18T23:29 ET', headline: 'h', today: [{ k: 'Thu Dec 24 08:30 ET - Jobless claims', v: 'half the time it runs 55+ pts', why: '' }], stats: [], next: [{ date: '2026-12-24', time: '08:30', kind: 'claims' }] },
  'nq/hubs/gamma.json': { asof: '2026-12-18', rows: [['2026-12-17', -1.5, 0.44], ['2026-12-18', -2.25, 0.45]], last: { date: '2026-12-18', gex: -2.25, dix: 0.45, pct: 0.1 }, neg_days: 2, days: 2 },
  'nq/hubs/bell.json': { asof: '2026-12-11T16:00:00-05:00', for: '2026-12-14', ready_at: '08:00 ET', overnight: { pts: 50, pct: 0.2, from: 100, to: 150, fresh: true, date: '2026-12-14' }, releases: [], like_days: [] },
  'nq/hubs/orderflow.json': { asof: '2026-11-26T23:55:00-05:00', headline: 'Wed Nov 25: passive buyers.', today: [] },
  'nq/hubs/rates.json': { asof: '2026-12-19 09:21 UTC', summary: { d: '2026-12-18', y2: 4.8, y10: 5, y30: 5.4, s210: 20, s3m10: 50, inverted: false }, fomc: { next: '2027-01-27' } },
};
const fx = async (p) => (FIX[p] ? JSON.parse(JSON.stringify(FIX[p])) : null);
const X = createConnect({ getJSON: fx, storage: mkStore(), now: () => NOW_S, model: async () => null });
r = keep(await X.ask('liquidity levels'));
ok(r && r.nodata === true && /did not load/.test(r.text) && /not loaded/.test(r.from) && r.intent === 'c_liquidity' && r.links[0].href === SITE + 'renaissance/hubs/liquidity.html', 'missing file: says which file and where to look (nodata)', r);
r = keep(await X.ask("what's the day plan"));
ok(/ · 12 days old$/.test(r.from) && /Old: this plan is 12 days old/.test(r.text) && /Tue Dec 8/.test(r.from), 'old file: the age is in the source line and the answer', r);
r = keep(await X.ask('next big one'));
ok(r.from === 'News reactions (NQ futures event study) · Fri 11:29 PM ET' && /Thu Dec 24 at 8:30 AM ET \(in 4 days\)/.test(r.text), 'an "... ET" date reads as New York time', [r.from, r.text]);
r = keep(await X.ask("what's the 10 year yield"));
ok(/ · Sat 4:21 AM ET$/.test(r.from), 'a "... UTC" date is shown in ET', r.from);
r = keep(await X.ask('what is the gex'));
ok(/negative: dealers chase moves/.test(r.text) && / · data to Fri Dec 18$/.test(r.from), 'a date-only file -> "data to <day>"; negative gamma in plain words', [r.text, r.from]);
r = keep(await X.ask('before the bell'));
ok(/card on file is for Mon Dec 14: old/.test(r.text) && /8:00 AM ET/.test(r.text), 'old before-the-bell card: says it is old and when the new one comes', r.text);
r = keep(await X.ask('who was in control'));
ok(/history, not today/.test(r.text) && / days old$/.test(r.from), 'old order-flow read: "history, not today"', [r.text, r.from]);
const Y = createConnect({ getJSON: async () => { throw new Error('offline'); }, storage: mkStore(), now: () => NOW_S, model: async () => { throw new Error('no model'); } });
const hubQs = ["what's the day plan", 'how did the brain do yesterday', 'gamma', 'liquidity levels', 'order flow read', 'regime', 'twin days', 'edge today', 'next big one',
  'next earnings', 'yield curve', 'what did the spiders find', 'before the bell', 'money plan', 'data hubs', '7-day clock'];
const ys = await Promise.all(hubQs.map((q) => Y.ask(q)));
ok(ys.every((x) => x && x.nodata === true && x.private === false && x.text.length > 20), 'offline (every file throws, no live model): each part answers honestly, nothing invented', ys.filter((x) => !x || !x.nodata).map((x, i) => hubQs[i]));
ok(ys.every((x) => !/\d{2,}/.test(x.text.replace(/7-day|7 calendar days|7 days|\d{1,2}:\d{2}|nq\/hubs\/[a-z_]+\.json|business\/plan\.json/g, ''))), 'offline answers carry no numbers (nothing made up)', ys.map((x) => x.text).filter((t) => /\d{2,}/.test(t.replace(/7-day|7 calendar days|7 days|\d{1,2}:\d{2}|nq\/hubs\/[a-z_]+\.json|business\/plan\.json/g, ''))));

/* ================================================================== F. the 7-day clocks (the live model's raw k7 block) */
const nowS = NOW_S / 1000;
const k7rows = () => [
  { id: 'mffu50k_eval', nm: 'Zlarior 50K', lf: '2026-12-16', base: 'fill', dl: '2026-12-22', hard: '2026-12-23', left: 3, ses: 2, act: '2026-12-22', on: true },
  { id: 'MFFU00009876', nm: 'Rapid EOD 25K', lf: '2026-12-14', base: 'fill', dl: '2026-12-20', hard: '2026-12-21', left: 1, ses: 1, act: '2026-12-18', on: false },
];
const clockOf = (o) => createConnect(Object.assign({ getJSON: fx, storage: mkStore(), now: () => NOW_S,
  model: async () => ({ m: { now: nowS, accounts: [], k7: null, pc: { heardT: nowS - 300 } }, raw: { lite: { k7: { t: nowS - 300, a: k7rows() } } } }) }, o || {}));
const K = clockOf();
r = keep(await K.ask('when must the Rapids trade'));
ok(/Rapid EOD 25K: last fill Mon Dec 14, MFFU's last day Mon Dec 21 \(tomorrow\), keep-alive OFF/.test(r.text) && !/Zlarior 50K/.test(r.text) && !/9876543/.test(r.text),
  'clock: one account\'s last day + keep-alive, never its account id', r.text);
ok(r.from === 'PC report (7-day clocks) · today 9:55 AM ET (5 min ago)' && r.private === false && r.links[0].href === SITE + 'renaissance/mffu.html', 'clock: source = the PC report with its age, MFFU center link', r.from);
r = keep(await K.ask('last day to trade'));
ok(/^Soonest: Rapid EOD 25K, MFFU's last day Mon Dec 21 \(tomorrow\)/.test(r.text) && /Zlarior 50K: last fill Wed Dec 16, MFFU's last day Wed Dec 23 \(in 3 days\), keep-alive ON: 1 micro Tue Dec 22 at 3:30 PM ET/.test(r.text), 'clock: the soonest first, then each account', r.text);
r = keep(await K.ask('is the keep-alive on'));
ok(/ON for Zlarior 50K/.test(r.text) && /OFF for Rapid EOD 25K/.test(r.text), 'clock: keep-alive on/off per account', r.text);
r = keep(await clockOf({ botName: 'Orion' }).ask('7-day clock'));
ok(/Orion 50K/.test(r.text) && !/Zlarior/.test(r.text), 'clock: the bot\'s own name (OLYMPUS_NAMES.bot / botName)', r.text);
r = keep(await clockOf({ storage: mkStore({ 'jarvis.manualTrades': { lit: '2026-12-19' } }) }).ask('7-day clock'));
ok(/Zlarior 50K: your hand trade Sat Dec 19 counted, MFFU's last day Sat Dec 26/.test(r.text), 'clock: the owner\'s own keep-alive trade (jarvis.manualTrades) moves the clock', r.text);
r = keep(await clockOf({ model: async () => ({ m: { now: nowS, accounts: [{ id: 'lit' }], pc: { heardT: nowS - 300 } }, raw: { lite: { k7: { t: nowS - 300, a: k7rows() } } } }) }).ask('7-day clock'));
ok(/Zlarior 50K/.test(r.text) && !/Rapid/.test(r.text), 'clock: only the accounts the live model shows (ren-live.js rule)', r.text);
r = keep(await clockOf({ model: async () => ({ m: { now: nowS, accounts: [], pc: {} }, raw: { lite: { k7: { t: nowS - 3 * 3600, a: k7rows() } } } }) }).ask('7-day clock'));
ok(/old: the PC may be off/.test(r.from), 'clock: an old PC report says so', r.from);
r = keep(await clockOf({ model: async () => ({ m: { now: nowS, accounts: [], k7: { n: 1, hard: '2026-12-23', act: '2026-12-22', on: true, names: ['Zlarior 50K'] } }, raw: {} }) }).ask('7-day clock'));
ok(/^7-day rule: 1 account needs a trade by Wed Dec 23 \(in 3 days; Zlarior 50K\)/.test(r.text), 'clock: falls back to the model\'s k7 summary', r.text);
r = keep(await clockOf({ model: async () => null }).ask('7-day clock'));
ok(r.nodata === true && /No 7-day clock/.test(r.text) && /not heard yet/.test(r.from), 'clock: no PC report -> says so', r);

/* ================================================================== G. Personal (private, read only) */
const PERS = { kind: 'olympus-personal', v: 1, updated: NOW_S - 86400e3,
  shifts: [{ id: 's1', kind: 'weekly', days: [1, 3], start: '09:00', end: '17:00', place: 'Store' }, { id: 's2', kind: 'once', date: '2026-12-20', start: '18:00', end: '23:00', place: 'Party gig' },
    { id: 's3', kind: 'weekly', days: [5], start: '22:00', end: '06:00', place: 'Night desk' }],
  bills: [{ id: 'b1', name: 'Rent', amount: 1500, due: '2026-01-01', every: 'month' }, { id: 'b2', name: 'Phone', amount: 80, due: '2026-11-22', every: 'month', autopay: true },
    { id: 'b3', name: 'Netflix', amount: 15.49, due: '2026-12-20', every: 'month' }, { id: 'b4', name: 'Car insurance', amount: 600, due: '2026-03-01', every: 'year' }],
  dates: [{ id: 'd1', name: 'Mom', date: '1960-12-25', kind: 'Birthday', yearly: true }, { id: 'd2', name: 'Driver licence', date: '2027-01-10', kind: 'Licence' }, { id: 'd3', name: 'Passport', date: '2026-06-01', kind: 'Passport' }],
  notes: [{ id: 'n1', text: 'Call the landlord about the heater', pin: true, at: NOW_S - 3600e3 }],
  spots: [{ id: 'p1', what: 'Passport', where: 'top drawer, blue folder' }, { id: 'p2', what: 'Spare keys', where: 'kitchen hook' }] };
const GEV = { at: NOW_S - 10 * 60e3, events: [
  { id: 'g1', t: 'Dentist', s: '2026-12-20T14:00:00-05:00', e: '2026-12-20T15:00:00-05:00', ad: false }, { id: 'g2', t: 'Holiday party', s: '2026-12-20', e: '2026-12-21', ad: true },
  { id: 'g3', t: 'Team sync', s: '2026-12-21T09:00:00-05:00', e: '2026-12-21T09:30:00-05:00', ad: false }, { id: 'g4', t: 'Old thing', s: '2026-12-19T09:00:00-05:00', e: '2026-12-19T10:00:00-05:00', ad: false }] };
const OWNER = 'Secret Person', OWNER_MAIL = 'someone@example.com';
const PST = mkStore({ 'ren.personal.v1': PERS, 'ren.personal.google.events': GEV, 'ren.personal.google.counts': { unread: 4, at: NOW_S - 5 * 60e3 }, 'olympus.me': OWNER, 'jarvis.email': OWNER_MAIL });
const P = createConnect({ getJSON: fx, storage: PST, now: () => NOW_S, model: async () => null });
r = keep(await P.ask('when do I work next'));
ok(r.text === 'Next shift: today, 6:00 PM to 11:00 PM · Party gig (in 8 h).' && r.private === true && r.from === 'Your Personal card (this phone) · saved Sat 10:00 AM ET'
  && r.links[0].href === SITE + 'renaissance/personal.html#work', 'work: the next shift (ET), PRIVATE, from the Personal card', r);
r = keep(await P.ask('do I work tomorrow'));
ok(r.text === 'Yes, tomorrow: 9:00 AM to 5:00 PM · Store.', 'work: a weekly shift on a named day', r.text);
r = keep(await P.ask('do I work on friday'));
ok(/Yes, Fri Dec 25: 10:00 PM to 6:00 AM · Night desk/.test(r.text), 'work: an overnight shift (ends the next morning)', r.text);
r = keep(await P.ask('what bills are due'));
ok(/Netflix \$15\.49 \(Sun Dec 20, today\)/.test(r.text) && /Phone \$80 \(Tue Dec 22, autopay\)/.test(r.text) && /\$95\.49 in all/.test(r.text) && /about \$1,645 across 4 bills/.test(r.text) && r.private,
  'bills: the next 7 days rolled forward from each due date, the total, the monthly load', r.text);
r = keep(await P.ask('any birthdays coming'));
ok(/Mom Fri Dec 25 \(in 5 days\)/.test(r.text) && !/Passport/.test(r.text) && r.private, 'dates: a yearly birthday rolls to this year', r.text);
r = keep(await P.ask('important dates'));
ok(/Driver licence \(Licence\) Sun Jan 10, 2027 \(in 21 days\)/.test(r.text) && /Expired: Passport \(Jun 1\)/.test(r.text), 'dates: coming up + expired', r.text);
r = keep(await P.ask('where did I put my passport'));
ok(r.text === 'Passport: top drawer, blue folder.' && r.private, 'personal: where things are', r.text);
r = keep(await P.ask('personal notes'));
ok(/pinned: "Call the landlord about the heater"/.test(r.text), 'personal: pinned notes', r.text);
const LST = mkStore({ 'ren.personal.lock': { kind: 'olympus-personal-lock', v: 1 }, 'ren.personal.home': { shifts: [{ s: NOW_S + 2 * 3600e3, e: NOW_S + 6 * 3600e3 }], bills7: 2, late: 1 } });
const L = createConnect({ getJSON: fx, storage: LST, now: () => NOW_S, model: async () => null });
r = keep(await L.ask('when do I work next'));
ok(/locked with a passcode, so I only see times: next shift starts today 12:00 PM \(in 2 h\)/.test(r.text) && r.private, 'locked Personal card: times only (ren.personal.home)', r.text);
r = keep(await L.ask('what bills are due'));
ok(/2 bills due in the next 7 days, 1 overdue/.test(r.text) && !/\$/.test(r.text), 'locked Personal card: bill counts, no names or $', r.text);
const E0 = createConnect({ getJSON: fx, storage: mkStore(), now: () => NOW_S, model: async () => null });
const empties = await Promise.all(['when do I work next', 'what bills are due', 'any birthdays coming', 'personal notes'].map((q) => E0.ask(q)));
ok(empties.every((x) => x && x.private === true && /^No |^Nothing saved/.test(x.text)), 'empty Personal card: says what to add and where, still private', empties.map((x) => x && x.text));
empties.forEach(keep);

/* ================================================================== H. Google (private, the phone's own copy) */
r = keep(await P.ask('next meeting'));
ok(r.text === 'Next: Dentist, today at 2:00 PM ET (in 4 h).' && r.private && r.from === 'Your Google calendar (saved on this phone) · 10 min ago', 'google: the next timed event (ET), PRIVATE, with the copy\'s age', r);
r = keep(await P.ask("what's on my Google calendar"));
ok(/All day today: Holiday party\./.test(r.text) && /Dentist/.test(r.text) && /Team sync/.test(r.text) && !/Old thing/.test(r.text), 'google: all-day + the next events, past ones left out', r.text);
r = keep(await P.ask('google calendar tomorrow'));
ok(r.text === 'Tomorrow on your Google calendar: 9:00 AM Team sync.', 'google: one day\'s list', r.text);
r = keep(await E0.ask("what's on my Google calendar"));
ok(r.nodata && r.private && /not connected/.test(r.text) && /Connect Google/.test(r.text) && r.links[0].href === SITE + 'renaissance/personal.html#pGoogle', 'google: no copy -> how to connect (Personal > Google)', r);
const gOld = (ageMs) => createConnect({ getJSON: fx, storage: mkStore({ 'ren.personal.google.events': Object.assign({}, GEV, { at: NOW_S - ageMs }) }), now: () => NOW_S, model: async () => null });
r = keep(await gOld(3 * 3600e3).ask('next meeting'));
ok(/\(Saved 3 h ago on this phone/.test(r.text), 'google: a copy over an hour old says its age', r.text);
r = keep(await gOld(9 * 86400e3).ask('next meeting'));
ok(r.nodata && /too old to trust/.test(r.text), 'google: a copy over a week old is not used', r.text);
r = keep(await gOld(-3600e3).ask('next meeting'));
ok(r.nodata && /not connected/.test(r.text), 'google: a copy dated in the future is ignored', r.text);
r = keep(await P.ask('any unread emails'));
ok(/Gmail: 4 unread emails when it was last counted/.test(r.text) && r.private, 'gmail: the unread count from the phone\'s copy', r.text);

/* ================================================================== I. facts() for the brain / the deep mode */
const f0 = await R.facts();
const lines = f0.split('\n');
ok(/^OLYMPUS NEW PARTS/.test(lines[0]) && lines.length >= 15 && /^- Day plan: .*\[Day plan \(NQ futures model\) · /.test(lines.find((l) => /^- Day plan:/.test(l)) || ''), 'facts(): one line per new part with its [source · age]', lines.slice(0, 3));
ok(lines.slice(1).every((l) => /\]$|not loaded right now\.$/.test(l)), 'facts(): every line ends with its source or says it did not load', lines.filter((l, i) => i && !/\]$|not loaded right now\.$/.test(l)));
ok(f0.length <= 4800 && /^- Money plan: /m.test(f0) && /^- 7-day clocks: /m.test(f0), "facts(): fits the chain's 5,000-character slot with every part kept (the last ones too)", f0.length);
const fp = await P.facts(), fpp = await P.facts({ personal: true });
ok(!/Dentist|Party gig|Netflix|Work shifts|Google calendar|Mom/.test(fp), 'facts(): Personal + Google left out by default (private)', fp.split('\n').filter((l) => /Dentist|Party gig|Netflix|Work shifts|Google calendar/.test(l)));
ok(/Work shifts: Next shift: today, 6:00 PM/.test(fpp) && /Google calendar: .*Dentist/.test(fpp) && /Bills: .*Netflix/.test(fpp), 'facts({ personal: true }): Personal + Google included (local use only)', fpp.split('\n').slice(-4));
ok(!/Secret Person|someone@example\.com/.test(fp + fpp), 'facts(): no owner name or email', '');
ok(fpp.length <= 4800 && /^- Google calendar: /m.test(fpp), 'facts({ personal: true }): also fits, its lines shortened rather than dropped', fpp.length);

/* ================================================================== J. the once-a-minute cache */
const cnt = {};
const C1 = createConnect({ getJSON: async (p) => { cnt[p] = (cnt[p] || 0) + 1; return disk(p); }, storage: mkStore(), now: () => NOW, model: async () => null });
await C1.ask("what's the day plan"); await C1.ask('how big a day is expected'); await C1.ask('gap fill odds'); await C1.facts(); await C1.facts();
ok(cnt['nq/hubs/dayplan.json'] === 1 && Object.values(cnt).every((n) => n === 1), 'cache: each file fetched once a minute at most (3 asks + 2 facts)', cnt);

/* ================================================================== J2. the Obsidian brain (day-1220-brain: nq/hubs/brain_summary.json) */
const BS = J('nq/hubs/brain_summary.json');
for (const q of ['what have we learned', "what's in the obsidian", 'what have we learned about the fed', 'what has Olympus learned about yields', 'what does the obsidian know', 'how many notes'])
  ok(match(q) === 'c_brain', `brain: "${q}" goes to the brain answer`, match(q));
for (const q of ['what have you learned about me', 'is obsidian connected', 'what did i write about drawdown', 'connect my obsidian', 'what did scout learn', "what's in my notes"])
  ok(match(q) !== 'c_brain', `brain: "${q}" stays with its own module`, match(q));
r = keep(await R.ask('what have we learned'));
ok(r.intent === 'c_brain' && r.text.includes(BS.total.toLocaleString('en-US')) && /^ZEUS Brain, the Obsidian \(brain_summary\.json\) · built /.test(r.from)
  && r.links.some((l) => /graph\.html$/.test(l.href)) && !r.private, 'brain: the summary (notes in the brain, by area) with its From line and the graph link', r);
ok(BS.areas.every((a) => r.text.includes(a.label.toLowerCase() + ' ' + a.n)), 'brain: every area with its count', r.text);
const fedItem = BS.newest.find((x) => /Scout: Fed$/.test(x.from));
r = keep(await R.ask('what have we learned about the fed'));
// 12-22: brain_summary.json's 'newest' rotates; with no Fed item in it today the honest answer is 'Nothing about fed in the newest ...' (never other topics)
ok((fedItem ? /^What Olympus learned about fed: /.test(r.text) && r.text.includes(fedItem.text.replace(/\.$/, '')) : /^Nothing about fed in the newest things the brain learned\./.test(r.text)) && !/Tesla/.test(r.text), 'brain: "about X" keeps to the items about X (or says there is none)', r.text);
const ylItem = BS.newest.find((x) => /Scout: Yields$/.test(x.from));
if (ylItem) {   // the positive path stays covered whenever a Yields note is among the newest
  r = keep(await R.ask('what has Olympus learned about yields'));
  ok(/^What Olympus learned about yields: /.test(r.text) && r.text.includes(ylItem.text.replace(/\.$/, '')) && !/Tesla/.test(r.text), 'brain: "about yields" lists the Yields note', r.text);
}
r = keep(await R.ask('what have we learned about pickleball'));
ok(/^Nothing about pickleball in the newest things the brain learned\./.test(r.text), 'brain: an unknown topic says so (no made-up answer)', r.text);
r = keep(await R.ask('what have we learned about trading'));
ok(!BS.lessons.length || r.text.includes(BS.lessons[0].text.replace(/\.$/, '').slice(0, 40)), 'brain: "about trading" gives the lessons', r.text);
const RB = createConnect({ getJSON: async (p) => (p === 'nq/hubs/brain_summary.json' ? null : disk(p)), storage: mkStore(), now: () => NOW, model: async () => null });
r = keep(await RB.ask("what's in the obsidian"));
ok(r.nodata === true && /brain_summary\.json did not load/.test(r.text), 'brain: a missing summary is said plainly', r.text);
ok(!/\$|\b(Zlarior|LIT|ATLAS|BLITZ)\b|\b(eval|funded|payout|balance)s?\b/i.test(ALL.filter((x) => x.intent === 'c_brain').map((x) => x.text).join(' ')), 'brain: no $, bot or account words in its answers');

/* ================================================================== K. every answer: links, privacy, numbers, voice */
const KEEPF = /^(renaissance|nq|journal|ledger|planner|jarvis|business|settings|kalshi|agency|alerts|widget|pc|aether)$/, SHELLS = /^(gate|hub|atlas|omega|world)$/;
function oldScreen(p) {                                   // tests/test_no_old_nav.py old_screen()
  const top = p.split('/')[0], rest = p.slice(top.length + 1);
  if (p === '' || p === 'index.html') return 'the old Zenith root';
  if (top === 'jarvis') return rest === '' || rest === 'index.html' ? 'the old JARVIS shell' : '';
  if (top.includes('.')) return '';
  if (rest && !rest.endsWith('.html') && !rest.endsWith('/')) return '';
  if (SHELLS.test(top)) return 'an old launcher';
  return KEEPF.test(top) ? '' : 'a retired app';
}
const badLinks = [];
for (const x of ALL) for (const l of x.links) {
  const rel = l.href.startsWith(SITE) ? l.href.slice(SITE.length) : null, file = rel ? rel.split('#')[0].split('?')[0] : '';
  if (!rel || !fs.existsSync(path.join(WEB, file)) || oldScreen(file) || !l.label) badLinks.push(`${x.intent} ${l.href}`);
}
ok(ALL.length >= 60 && !badLinks.length, `links: every link of ${ALL.length} answers is a current page on this site that exists`, badLinks.slice(0, 8));
ok(ALL.every((x) => Array.isArray(x.links) && x.links.length >= 1 && x.links.length <= 3), 'links: 1 to 3 per answer', ALL.filter((x) => !(x.links.length >= 1 && x.links.length <= 3)).map((x) => x.intent));
const PRIV = new Set(['c_work', 'c_bills', 'c_dates', 'c_personal', 'c_gcal', 'c_gmail']);
ok(ALL.every((x) => x.private === PRIV.has(x.intent)), 'private: true exactly for Personal + Google answers', ALL.filter((x) => x.private !== PRIV.has(x.intent)).map((x) => x.intent));
ok(ALL.every((x) => typeof x.from === 'string' && x.from.length > 8 && /^c_[a-z]+$/.test(x.intent) && typeof x.say === 'string'), 'every answer: intent c_<name>, a from line, a voice line', ALL.filter((x) => !x.from).map((x) => x.intent));
const leaks = ALL.filter((x) => /Secret Person|someone@example\.com|[\w.+-]+@[\w-]+\.[a-z]{2,}|https?:\/\/|www\.|\d{6,}/.test(x.text + ' ' + x.from));
ok(!leaks.length, 'no owner name, email, web address or account-id-like number in any answer', leaks.map((x) => x.text.slice(0, 120)));
ok(ALL.every((x) => !/[$%<>]/.test(x.say)), 'voice: no "$", "%" or markup read out', ALL.filter((x) => /[$%<>]/.test(x.say)).map((x) => x.say.slice(0, 100)));
ok(ALL.every((x) => !/[<>]/.test(x.text) && x.text.length <= 1500), 'text: plain, at most 1,500 characters', ALL.filter((x) => /[<>]/.test(x.text) || x.text.length > 1500).map((x) => x.intent));

/* ================================================================== L. the module's own code */
const code = fs.readFileSync(SRC, 'utf8');
const body = code.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:'"`\\])\/\/[^\n]*/g, '$1');
ok(!/https?:\/\//.test(body) && !/\bwww\./.test(body), 'code: no outside host (only the site\'s own files)', (body.match(/https?:\/\/[^\s'"`]*/g) || []).slice(0, 3));
ok(!/\(\?<[=!]/.test(code), 'code: no regex lookbehind (Safari 15)');
ok(!/innerHTML|outerHTML|document\.|eval\(|new Function/.test(body), 'code: no DOM writes, no eval');
ok(!/setItem|removeItem|\.clear\(/.test(body), 'code: never writes to the phone\'s storage (read only)');
ok(!/OLYMPUS_NAMES\.me|names\.me\b|olympus\.me/.test(body), 'code: never reads the owner\'s name (only OLYMPUS_NAMES.bot)');
const pagesOld = Object.entries(M.PAGES).filter(([, v]) => !fs.existsSync(path.join(WEB, v[0].split('#')[0])) || oldScreen(v[0].split('#')[0]));
ok(!pagesOld.length && Object.keys(M.PAGES).length >= 15, 'code: every page in PAGES exists and is a current page', pagesOld);
const filesMissing = Object.values(M.FILES).filter((p) => !fs.existsSync(path.join(WEB, p)));
ok(!filesMissing.length, `code: every file in FILES is on the site (${Object.keys(M.FILES).length} files)`, filesMissing);

/* ================================================================== M. the defaults a page uses (no opts) */
const realFetch = globalThis.fetch, seen = [];
globalThis.fetch = async (url, init) => {
  seen.push([String(url), init && init.cache]);
  const rel = String(url).startsWith(SITE) ? String(url).slice(SITE.length) : null;
  if (!rel || !fs.existsSync(path.join(WEB, rel))) return { ok: false, json: async () => null };
  return { ok: true, json: async () => JSON.parse(fs.readFileSync(path.join(WEB, rel), 'utf8')) };
};
globalThis.window = { OLYMPUS_NAMES: { bot: 'Orion', me: OWNER },
  REN: { model: (raw, s) => ({ now: s, accounts: [], pc: {} }), load: async () => ({ lite: { k7: { t: Date.now() / 1000 - 60, a: k7rows() } } }), last: { m: null, raw: null } } };
globalThis.localStorage = mkStore({ 'ren.personal.v1': PERS, 'olympus.me': OWNER });
const DF = createConnect();
r = keep(await DF.ask('setup quality today'));
ok(seen.length === 1 && seen[0][0] === SITE + 'nq/hubs/edge.json' && seen[0][1] === 'no-cache' && /Orion/.test(r.text) && !/Zlarior|\bLIT\b/.test(r.text),
  'defaults: fetch from the site root (no-cache), the bot name from OLYMPUS_NAMES.bot', [seen, r.text.slice(0, 200)]);
r = keep(await DF.ask('7-day clock'));
ok(/Orion 50K/.test(r.text) && /Rapid EOD 25K/.test(r.text) && /PC report \(7-day clocks\) · /.test(r.from), "defaults: the page's live model (window.REN.load + model)", r.text);
r = keep(await DF.ask('do I work tomorrow'));
ok(r.private === true && !/No work shifts saved/.test(r.text), "defaults: the phone's localStorage (read only)", r.text);
ok(!ALL.some((x) => (x.text + x.from).includes(OWNER)), 'defaults: the owner\'s name (OLYMPUS_NAMES.me, olympus.me) never shows');
globalThis.fetch = realFetch; delete globalThis.window; delete globalThis.localStorage;

console.log(`\n${pass}/${pass + fail} passed`);
process.exit(fail ? 1 : 0);
