// JARVIS "know" (tools/web_public/jarvis/know.js): the fact finder by meaning, and fits(), the guard against a wrong number. Node, no browser.
//   node tests/test_jarvis_know.mjs [--misses]        (from the repo root)
// HELD OUT: every phrasing of every fact is taken out of the index once and asked: right / no answer / wrong. Floors: answered right 50%, wrong 2%.
//   (Phrasings of one fact resemble each other, so this reads better than strangers' wordings: tests/jarvis_bank2.json is the honest exam.)
// Numbers are compared with the committed files, so a nightly rebuild is not a red.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

process.env.TZ = 'America/New_York';
const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), WEB = path.join(REPO, 'tools', 'web_public'), JV = path.join(WEB, 'jarvis');
let pass = 0, fail = 0;
const ok = (c, name, d) => { if (c) { pass++; console.log('PASS ' + name); } else { fail++; console.log('FAIL ' + name + (d === undefined ? '' : '  -> ' + (typeof d === 'string' ? d : JSON.stringify(d)).slice(0, 400))); } };
const { createReachPack } = await import(pathToFileURL(path.join(JV, 'reach.js')).href), { fits, LIMITS } = await import(pathToFileURL(path.join(JV, 'know.js')).href);
const read = (p) => { try { return fs.readFileSync(path.join(WEB, p), 'utf8'); } catch (_) { return null; } }, J = (p) => JSON.parse(read(p));
const fmt = (x, d) => Number(x).toLocaleString('en-US', { maximumFractionDigits: d || 0 }), NOW = J('board/board.json').t * 1000 + 12 * 3600e3;
const P = createReachPack({ getJSON: async (p) => { const t = read(p); return t ? JSON.parse(t) : null; }, getText: async (p) => read(p), storage: { getItem: () => null, setItem() {}, removeItem() {} }, live: () => null, now: () => NOW, botName: 'Zlarior' });
const K = P.know, B = Object.fromEntries(J('board/board.json').accounts.map((a) => [a.key, a]));

/* ---------------------------------------------------------------- the held-out score */
const VAL = { acct: ['atlas', '50k', 'rapid 2', '25k #2'], co: ['nvidia', 'apple', 'tesla'], mat: ['10 year', '2 year', '3 month'], r50: ['rapid 50k'] };
const fill = (p, f, j) => p.replace(/~(acct|co|mat|r50)/g, (m, k) => VAL[k][j % VAL[k].length]).replace(/~rel/g, /^rate/.test(f.id) ? 'fed' : ['cpi', 'nfp', 'ppi'][j % 3]).replace(/~per/g, /pwh/.test(f.id) ? 'last week' : /prior/.test(f.id) ? 'yesterday' : /sunday/.test(f.id) ? 'sunday' : /^news/.test(f.id) ? 'next week' : /^rate/.test(f.id) ? 'this month' : ['this week', 'last week'][j % 2]);
const FAM = new Map(); /const FAMILY = \[(.*?)\];/s.exec(read('jarvis/know.js'))[1].match(/'[^']+'/g).forEach((l, i) => l.slice(1, -1).split(' ').forEach((x) => FAM.set(x, i)));
const same = (a, b) => a === b || (FAM.has(a) && FAM.get(a) === FAM.get(b)), T = [], t0 = performance.now();
K.facts.forEach((f, i) => f.phr.forEach((p, j) => { const q = fill(p, f, j), m = K.match(q, [i, j]); T.push({ q, want: f.id, got: m && m.id }); }));
const ms = (performance.now() - t0) / T.length, right = T.filter((x) => x.got && same(x.got, x.want)).length / T.length, wrong = T.filter((x) => x.got && !same(x.got, x.want));
console.log(`HELD OUT: ${K.facts.length} facts, ${T.length} phrasings: right ${(right * 100).toFixed(1)}%, wrong ${(100 * wrong.length / T.length).toFixed(1)}%, no answer ${(100 * (1 - right - wrong.length / T.length)).toFixed(1)}% · ${ms.toFixed(2)} ms a question · limits ${JSON.stringify(LIMITS)}`);
if (process.argv.includes('--misses')) wrong.forEach((x) => console.log(`  "${x.q}": ${x.want} -> ${x.got}`));
ok(right >= 0.5, 'HELD OUT: at least half answered right', right); ok(wrong.length / T.length <= 0.02, 'HELD OUT: at most 2% wrong', wrong.length / T.length); ok(ms < 12, 'FAST: under 12 ms a question here', ms);
ok(new Set(K.facts.map((f) => f.id)).size === K.facts.length && K.facts.every((f) => f.phr.length >= 4), 'FACTS: one line each, 4+ phrasings', K.facts.filter((f) => f.phr.length < 4).map((f) => f.id));
const full = K.facts.flatMap((f) => f.phr.map((p, j) => [fill(p, f, j), f.id])).map(([q, id]) => [q, id, (K.match(q) || {}).id]).filter((x) => x[2] && !same(x[1], x[2]));
ok(full.length <= 12, `KNOWN: its own phrasings find their own fact (${full.length} go to a neighbour)`, full.slice(0, 8));

/* ---------------------------------------------------------------- every fact reads, and says where from */
const OTHERS = new Set(['nq.open', 'nq.opens', 'ag.first', 'ag.script', 'ag.sold']), texts = [];      // these are other modules' own answers: null here, so the chain goes on
for (const f of K.facts) {
  const j = Math.max(0, f.phr.findIndex((p) => !/~acct/.test(p) || /^acct|^pay|^clock|^odds/.test(f.id))), q = fill(f.phr[j], f, 0), m = K.look(/^bot/.test(f.id) ? q.replace('atlas', 'zlarior') : q);
  let r = null; try { r = await f.read(m ? m.S : { a: [] }, q); } catch (e) { r = { text: '', err: e.message }; }
  if (OTHERS.has(f.id)) continue; if (r && r.text) texts.push(r.text); if (!(r && r.text && r.from && !/undefined|NaN|null|\[object/.test(r.text))) ok(false, `READS ${f.id}`, r);
}
ok(texts.length === K.facts.length - OTHERS.size, `READS: ${texts.length} facts answer from the files, each with its source`);
ok(!texts.some((t) => /BLITZ|START_BOT|I APPROVE|arm (it|the bot)/i.test(t)), 'HARD LINE: no order, no hidden bot, no start file');

/* ---------------------------------------------------------------- numbers against the files, in his spelling */
const R = J('nq/hubs/rates.json'), L = J('nq/hubs/liquidity.json'), F = J('research/foundry/leaderboard.json'), A = J('business/atlas_only.json'), RU = J('ledger/rules.json').plans, G = J('nq/hubs/events.json'), tb = R.curve.at(-1)[1 + R.mats.findIndex((x) => /^3 Mo/i.test(x))];
const day = (d) => new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric' }).format(new Date(d + 'T12:00:00Z'));
for (const [q, want] of [
  ['how much is left on rapid too', `$${fmt(B.rapid2.to_pass)} more`], ['what does the second rapid need to pass', `$${fmt(B.rapid2.to_pass)} more`], ['how much does the small zlarior need', `$${fmt(B.fresh25.to_pass)} more`], ['50k needs how much more', `$${fmt(B.zlarior.to_pass)} more`],
  ['how much wiggle room on atlas', `$${fmt(B.atlas.room)} of room`], ['how much can the big account lose in a day', '$1,000 a day'], ['max daily loss on the rapid', '$500 a day'], ['whats the most i can take from atlas at once', `$${fmt(RU.builder_25k.payout.max)} at a time`], ['smallest amount i can take out', `$${fmt(RU.builder_25k.payout.min)}`],
  ['average daily range', `${fmt(L.adr)} points`], ['3 month tbill', `${fmt(tb, 2)}%`], ['when do they meet about rates again', day(R.fomc.next)], ['how many versions of strategies have been run', fmt(F.n_variants_total)], ['how many leads are hot', 'hot leads'],
  ['how bad is cpi for nq', `${fmt(G.reactions.cpi.m5)} points`], ['which one is a long shot', 'Worst odds'], ['who is the closest to blowing', 'least room'], ['how fast is a site done', 'days'], ['wich acount has the least room', 'least room'],
]) { const r = await K.ask(q); ok(r && r.text.includes(want) && r.from, `FACT "${q}" -> ${want}`, r && r.text); }
{ const r = await P.ask('how much could we make a month'); ok(r && r.text.includes('$' + fmt(A.rows.H2.usd_month)) && r.text.includes('$' + fmt(A.rows.H2.net_month)), 'FACT the month: the ATLAS-only estimate, before and after tax', r && r.text); }

/* ---------------------------------------------------------------- not his files, not his to ask here: null */
for (const q of ['should i buy another eval', 'arm the bot', 'close my trade', 'put a stop at 27900', 'turn trading back on for lit', 'whats due tomorrow', 'remind me to call mom', 'when is my dentist appointment', 'how much is my rent', 'teach me about options', 'whats the capital of france', 'write me a poem about money', 'translate hello to spanish',
  'how did we do in october', 'what did atlas make in march', 'how did apple do today', 'when did i buy the rapid', 'when did atlas get funded', 'what version is the bot on', 'whats bitcoin at', 'how do i cook rice', 'what is the weather', 'who won the game last night', 'options']) { const r = await K.ask(q); ok(r === null, `NULL "${q}"`, r && r.text); }

/* ---------------------------------------------------------------- fits(): the wrong kind of answer never passes, the right one always does */
const ACCT = 'ATLAS funded +$429 (MFFU counts from $0), $921 to its first payout, $546 room.', at = Date.parse('2026-12-25T20:00:00Z');
const NO = [
  ['whats the 10 year at', '0 trades in the last 14 days; I count them all as unrated.', 'brain'], ['did the fed cut', '0 trades in the last 14 days.', 'brain'], ['whats inflation at', '0 trades in the last 14 days.', 'brain'], ['how many leads do we have', '0 trades in the last 14 days.', 'brain'],
  ['what time is the cutoff monday', 'It is 3:00 PM ET.', 'brain', 'time'], ['what time is my dentist appointment', 'It is 3:00 PM.', 'brain', 'time'], ['how much does the rapid need', ACCT, 'answers', 'acct'], ['what did atlas make in march', ACCT, 'answers', 'acct'], ['what did atlas make last month', ACCT, 'answers', 'acct'],
  ['average daily range', 'Wed Dec 23: range 491 pts.', 'connect'], ['max payout on atlas', 'The first payout is $250.', 'now'], ['when is the next fed decision', 'FOMC minutes, Wed Dec 30 at 2:00 PM ET.', 'answers'], ['how much is due upfront on the starter', 'Starter site: $1,500, then $79 a month.', 'answers'],
  ['how many versions did we test', '128 strategies tested, 0 survived.', 'connect'], ['odds the 50k passes', 'Zlarior 50K is at $51,238.', 'now', 'n_acct'], ['when does nvidia report', 'NQ moves about 243 points.', 'connect'], ['whats the win rate for lit', ACCT, 'answers', 'acct'], ['whats the stop on atlas', ACCT, 'answers', 'acct'],
  ['how much did i pay for rapid 2', 'Rapid EOD 25K #2 is at $24,886, $1,614 to pass, $866 of room.', 'now', 'n_acct'], ['how much is one tick', 'Mark the top Compass item done? Say yes or no.', 'brain', 'action_confirm'], ['how much would i lose if atlas blew up', ACCT, 'answers', 'acct'], ['how many leads are roofers', '1,577 leads found in 16 towns.', 'answers', 'agency'],
]; const YES = [
  ['whats atlas at', ACCT, 'answers', 'acct'], ['how much room on atlas', ACCT, 'answers', 'acct'], ['how are my accounts', ACCT, 'answers', 'acct'], ['what time is it', 'It is 3:00 PM ET.', 'brain', 'time'], ['when do i get paid', 'No date yet: trading is paused until Tue Jan 5.', 'now'], ['whats the 10 year at', 'The 10-year Treasury yields 5.04%.', 'connect'],
  ['what did we make in march', 'That is not in your files, so I will not guess.', 'search'], ['when is cpi', 'CPI: Wed Jan 13 at 8:30 AM ET.', 'connect'], ['how much did we lose this week', 'This week (Dec 21 - Dec 25): -$468.50 over 5 live trades.', 'biz'], ['do we trade fomc', 'No, they trade through releases with their normal stop.', 'reach'], ['why is trading off', 'Trading is paused until Tue Jan 5.', 'now'],
];
for (const [q, text, src, intent] of NO) { const x = fits(q, { text, src, intent }, at); ok(typeof x === 'string', `GUARD drops "${q}" <- ${text.slice(0, 44)}`, x); }
for (const [q, text, src, intent] of YES) { const x = fits(q, { text, src, intent }, at); ok(x === true, `GUARD keeps "${q}" <- ${text.slice(0, 44)}`, x); }
ok(typeof fits('x', null) === 'string' && typeof fits(null, {}) === 'string' && fits('open the planner', { text: 'Opening.', intent: 'r_open', src: 'reach' }) === true, 'GUARD: nothing breaks it');

/* ---------------------------------------------------------------- the file itself */
const code = read('jarvis/know.js');
ok(!/\(\?<[=!]/.test(code), 'CODE: no regex lookbehind (iPhone Safari 16)'); ok(!/\b(document|localStorage|fetch|XMLHttpRequest|innerHTML)\b/.test(code), 'CODE: no page, no store, no request'); ok(!/https?:\/\//.test(code), 'CODE: no outside host'); ok(code.length < 160e3, `CODE: ${(code.length / 1024).toFixed(0)} KB`);
console.log(`\n${pass}/${pass + fail} passed`); process.exit(fail ? 1 : 0);
