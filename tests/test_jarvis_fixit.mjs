// JARVIS fix-it mode (Phase 3, 2026-12-20; owner: "why aren't the Rapids trading?"): tools/web_public/jarvis/fixit.js in node.
// The bot light's own functions (renaissance/botlight.js, loaded the way tests/test_botlight.py loads it) and the real ren-live model run
// on made-up PC posts; nothing touches the network (fetch is a fake), nothing is armed, placed or sized.
//     node tests/test_jarvis_fixit.mjs          (from the repo root; ~1 s; also run by python -X utf8 -m tests.test_jarvis_inbox)
// a. match(): troubleshooting questions only; the dashboards' plain status / number questions (tests/test_jarvis_answers.py BANK) stay theirs
// b. diagnose(): both Rapids missing from NinjaTrader (market open, and the real Sunday before their last day), NinjaTrader closed on a planned
//    day off, PC silent, bot down, all fine, 7-day last day (keep-alive off / on / past the cut-off), an account on but not armed, bars stale,
//    NinjaTrader disconnected, room near the floor, PC late, no report, no bot light, the page's live light newer than the post
// c. send(): one POST to the ntfy inbox, 5 a day, the same text within 1 h = dup, nothing private in the body, failures not counted
// d. static: no outside host but ntfy.sh, no innerHTML, no arm / order / sizing action in the module or in any reply, fixit_feed.json
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
import path from 'node:path';
import fs from 'node:fs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const WEB = path.join(ROOT, 'tools', 'web_public');
const SITE = pathToFileURL(WEB + path.sep).href;
const require = createRequire(import.meta.url);
const BL = require(path.join(WEB, 'renaissance', 'botlight.js'));
const FX = await import(pathToFileURL(path.join(WEB, 'jarvis', 'fixit.js')).href);
const REN = await import(pathToFileURL(path.join(WEB, 'renaissance', 'ren-live.js')).href);
const SRC = fs.readFileSync(path.join(WEB, 'jarvis', 'fixit.js'), 'utf8');
const INBOX = JSON.parse(fs.readFileSync(path.join(WEB, 'jarvis', 'fixit_feed.json'), 'utf8'));

const results = [];
const check = (name, ok, detail) => { results.push(!!ok); console.log((ok ? 'PASS ' : 'FAIL ') + name + (ok ? '' : '  -> ' + JSON.stringify(detail).slice(0, 900))); };

/* ------------------------------------------------------------------------------------------------ the made-up world */
const ET = (y, mo, d, h, mi) => Date.UTC(y, mo - 1, d, h + 5, mi) / 1000;      // December: New York = UTC-5
const MON10 = ET(2026, 12, 21, 10, 0), SUN14 = ET(2026, 12, 20, 14, 0), SAT14 = ET(2026, 12, 19, 14, 0), TUE11 = ET(2026, 12, 22, 11, 0), TUE1630 = ET(2026, 12, 22, 16, 30);
const OFF = ['2026-12-16', '2026-12-18', '2026-12-19', '2026-12-20'];        // pc_off.json's planned days (the site's copy on 12-20)
const NT3 = [['6016', 'mffu50k_eval', 'F'], ['6019', 'b25k_2', 'F'], ['6018', 'atlas', 'F']];
const NT5 = [...NT3, ['6020', 'rapid', 'F'], ['6021', 'rapid2', 'F']];
const addD = (ymd, n) => { const d = new Date(ymd + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
const k7 = (lfs, on) => Object.entries(lfs).map(([id, lf]) => ({ id, nm: { mffu50k_eval: 'Zlarior 50K', b25k_2: 'Zlarior 25K #2', atlas: 'ATLAS 25K funded', rapid: 'Rapid EOD 25K', rapid2: 'Rapid EOD 25K #2' }[id],
  lf, base: 'fill', dl: addD(lf, 6), hard: addD(lf, 7), act: addD(lf, 6), on: on && id in on ? on[id] : true }));
const FAR = { mffu50k_eval: '2026-12-18', b25k_2: '2026-12-18', atlas: '2026-12-18', rapid: '2026-12-18', rapid2: '2026-12-18' };
const NEAR = { ...FAR, rapid: '2026-12-15', rapid2: '2026-12-15' };
function post(now, x) {
  const o = x || {};
  const base = {
    kind: 'le-live', lite: true, t: now - 180, nx: 600, price: 26688.25, psym: 'MNQ 03-27', model_state: 'LIT: watching for a sweep + inducement + CISD (entries until 15:30 ET)',
    pc: { running: true, adapter: 'ninjatrader', glance: { bots: [{ id: 'lit', on: true, armed: true, mode: 'LIVE', room: 1377, mll: 2000, wait: 'Waiting for the London sweep (MFFUEVBLDR…0000)' },
      { id: 'atlas', on: true, armed: true, mode: 'ATLAS MFFUSFBLDR…9999', room: 1100, mll: 1000, wait: 'EMA: done for today (1 trade a day)' }, { id: 'b25k_2', room: 640, mll: 1000 }, { id: 'rapid', room: 900, mll: 1000 }, { id: 'rapid2', room: 870, mll: 1000 }] } },
    reporter: { t: now - 180, server: true, nt: true, nc: 1, market_open: true, problems: [] }, pc_verdict: { code: 'TRADING', reason: 'routing to MFFUEVBLDR…0000 through NinjaTrader' },
    ar: { lit: [1, 1], b25k_2: [1, 1], atlas: [1, 1], rapid: [1, 1], rapid2: [1, 1], blitz: [1, 0] },
    nt: { t: now - 180, a: NT5 }, k7: { t: now - 180, a: k7(FAR) },
    board: { lit: { room: 1377, mll: 2000, window: { open: true, text: 'entry window open until 15:30 ET' } }, atlas: { room: 1100, mll: 1000, status: 'funded', profit: 401, waiting: 'EMA: done for today (1 trade a day)' } },
    mf: { a: [{ id: 'atlas', nm: 'ATLAS 25K funded', eq: [0, 401], f: { cp: 401 } }, { id: 'rapid', nm: 'Rapid EOD 25K', eq: [0, 120] }, { id: 'rapid2', nm: 'Rapid EOD 25K #2', eq: [0, 90] }] },
  };
  const out = { ...base, ...o };
  if (o.reporter) out.reporter = { ...base.reporter, ...o.reporter };
  if (o.pc) out.pc = { ...base.pc, ...o.pc };
  if (o.k7rows) out.k7 = { t: now - 180, a: o.k7rows };
  return out;
}
const memStore = () => { const m = new Map(); return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => { m.set(k, String(v)); }, removeItem: (k) => m.delete(k), _m: m }; };
function world(now, lite, o) {
  const x = o || {}, raw = { lite, home: null, off: { days: x.off || OFF }, board: null };
  let t = now;
  const F = FX.createFixit({ feed: async () => (x.noFeed ? null : lite), model: async () => (x.noModel ? null : { m: REN.model(raw, t), raw }), botlight: x.botlight !== undefined ? x.botlight : BL,
    now: () => t, storage: x.storage !== undefined ? x.storage : memStore(), fetch: x.fetch || (async () => ({ ok: false, status: 404, json: async () => null })), inbox: x.inbox });
  return { F, set: (v) => { t = v; } };
}
const codes = (r, lvl) => r.findings.filter((f) => !lvl || f.level === lvl).map((f) => f.code);
const probs = (r) => r.findings.filter((f) => f.level === 'bad' || f.level === 'warn');
const by = (r, code, who) => r.findings.find((f) => f.code === code && (!who || f.who === who));
const replies = [];                                               // every reply, for the d. checks (no arm / order / sizing words)
const ask = async (w, q) => { const r = await w.F.diagnose(q); replies.push(r); return r; };
const sameSite = (r) => r.links.length >= 1 && r.links.every((l) => typeof l.href === 'string' && l.href.indexOf(SITE) === 0 && fs.existsSync(fileURLToPath(l.href)));

/* ------------------------------------------------------------------------------------------------ a. match() */
const POS = ["why aren't the rapids trading?", 'Why arent the Rapids trading', 'why no trades today?', "what's wrong?", 'whats wrong with the bot', 'is anything broken?', 'fix the bot', 'fix it',
  'can you fix the bot', 'why is the light amber?', 'why is the bot light red', 'why is the light grey', 'bot not working', 'the bots are not working', 'check the bots', 'diagnose', 'troubleshoot',
  'is NinjaTrader ok?', 'is ninjatrader okay', 'Is the PC OK?', 'is everything ok', "why didn't zlarior trade today", 'why is atlas not armed', 'why is the bot off', 'why is the PC silent',
  "the bots aren't trading", 'rapids not trading', 'nothing is trading', "what's the problem", 'run a health check', 'why isnt atlas trading', 'why is the rapid not in ninjatrader',
  "why hasn't the 50k traded", 'something wrong with the rapids?', 'the bot is down', 'any problem with the bots?', 'why is it red', 'debug the bots', 'what went wrong', 'is the keep alive working',
  'why are the price bars stale?', 'the feed is stale'];
const NEG = ['how are the bots', 'how are my accounts', 'how much room does ATLAS have', 'how much room', 'are the bots running', 'is the PC on', "how's the PC", "what's the bot's status",
  'how do I restart the bot', 'any trades today', 'why did ATLAS lose today', 'why is NQ down', 'why is atlas down today', "why don't we trade more", 'explain the 7 day rule', 'what do you think',
  'is the market open', 'fix the page layout', 'remind me to check the bots', 'what is the balance', 'how much is at stake', 'why is the market closed', 'what are the NQ levels', 'is kalshi working',
  'how is the agency doing', 'change the theme', 'brief me', 'good morning', 'what should I do today', 'when is CPI', 'what is LIT waiting for', 'open bots HQ', '', '   ', 'x'.repeat(400),
  'what is the NQ price', 'are the bars fresh'];
check('a. match(): every troubleshooting question is ours (why not trading, what is wrong, fix, light colour, not working, check, diagnose, is NinjaTrader ok)',
  POS.every((q) => FX.match(q)), POS.filter((q) => !FX.match(q)));
check("a. match(): plain status / number questions stay with the dashboards' answers (how are the bots, how much room, is the PC on, P&L 'down', strategy 'why')",
  NEG.every((q) => !FX.match(q)), NEG.filter((q) => FX.match(q)));
const bankSrc = fs.readFileSync(path.join(ROOT, 'tests', 'test_jarvis_answers.py'), 'utf8');
const bankBody = bankSrc.slice(bankSrc.indexOf('BANK = ['), bankSrc.indexOf('\n]\n', bankSrc.indexOf('BANK = [')));
const BANK = [...bankBody.matchAll(/^\s+\("([^"]+)", "((?:[^"\\]|\\.)*)", \[/gm)].map((m) => [m[1], m[2].replace(/\\'/g, "'")]);
const bankRows = bankBody.split('\n').filter((l) => /^\s+\("/.test(l)).length;
const bankTrue = BANK.filter(([, q]) => FX.match(q)).map(([id, q]) => `${id} ${q}`);
console.log(`     BANK sweep: ${BANK.length} questions, match() true for ${bankTrue.length}: ${JSON.stringify(bankTrue)}`);
check(`a. the BANK sweep (tests/test_jarvis_answers.py, ${BANK.length} questions): match() false for all but 'n11 is NinjaTrader connected' (the dashboards say 'connected' even with an account missing from NinjaTrader's list)`,
  BANK.length >= 150 && BANK.length === bankRows && bankTrue.length <= 1 && bankTrue.every((x) => x.startsWith('n11 ')), { n: BANK.length, rows: bankRows, bankTrue });
const t0 = Date.now(); for (let i = 0; i < 2000; i++) FX.match(POS[i % POS.length] + ' ' + NEG[i % NEG.length]);
check('a. match() is instant and needs no data (2,000 questions < 1 s; createFixit().match is the same function)', Date.now() - t0 < 1000 && FX.createFixit({ botlight: null }).match === FX.match, Date.now() - t0);
check('a. whoOf(): Rapids = both Rapids (+ #3 when it exists), "Rapid #2", ATLAS, Zlarior 50K, 25K #2, "Zlarior" = both Zlarior accounts, nothing named = every account',
  JSON.stringify(FX.whoOf("why aren't the rapids trading")) === '["rapid","rapid2","rapid3"]' && JSON.stringify(FX.whoOf('is rapid #2 ok')) === '["rapid2"]'
  && JSON.stringify(FX.whoOf('why isnt atlas trading')) === '["atlas"]' && JSON.stringify(FX.whoOf('why no trades on the 50k')) === '["lit"]'
  && JSON.stringify(FX.whoOf("why hasn't the 25k #2 traded")) === '["b25k_2"]' && JSON.stringify(FX.whoOf('why didnt zlarior trade')) === '["lit","b25k_2"]'
  && FX.whoOf('what is wrong') === null, [FX.whoOf("why aren't the rapids trading"), FX.whoOf('is rapid #2 ok'), FX.whoOf('why didnt zlarior trade')]);

/* ------------------------------------------------------------------------------------------------ b. diagnose() */
// b1. THE OWNER'S CASE: both Rapids armed but missing from NinjaTrader's account list, market open, MFFU's last day tomorrow
{
  const w = world(MON10, post(MON10, { nt: { t: MON10 - 180, a: NT3 }, k7rows: k7(NEAR) }));
  const r = await ask(w, "why aren't the rapids trading?");
  console.log('     --- (a) both Rapids missing from NinjaTrader, market open (Mon Dec 21 10:00 ET) ---\n' + r.text.split('\n').map((l) => '     | ' + l).join('\n') + '\n     say: ' + r.say + '\n     request: ' + JSON.stringify(r.request));
  const one = (code) => r.findings.filter((f) => f.code === code), nm = one('nt_missing'), k = one('k7_unreachable'), BOTH = 'Rapid EOD 25K and Rapid EOD 25K #2';
  check('b1. Rapids missing (market open): ONE nt_missing + ONE k7_unreachable finding (the same problem on both = one finding naming both), both bad (the bot light\'s own lost = armed, not in its list)',
    nm.length === 1 && nm[0].level === 'bad' && nm[0].who === BOTH && nm[0].text.startsWith(BOTH + ' cannot trade: they are armed') && nm[0].fix.includes('connect the logins of ' + BOTH)
    && k.length === 1 && k[0].level === 'bad' && k[0].who === BOTH && k[0].text.startsWith('7-day rule: ' + BOTH + ' have had no trade since Tue Dec 15')
    && k[0].fix.includes('ask Claude for the next click: they need the keep-alive trade before 4:05 PM ET today') && r.intent === 'fixit'
    && BL.model(BL.slim(post(MON10, { nt: { t: MON10, a: NT3 } })), MON10 - 180, MON10, OFF).lost.join() === 'rapid,rapid2', r.findings);
  check('b1. the cause and the fix in plain words: Control Center > Connections, the Accounts tab, the light green in 15 min else BOTS_BACK.bat, ask Claude for the next click before 4:05 PM ET today, MFFU\'s last day Tue Dec 22',
    /^Rapid EOD 25K and Rapid EOD 25K #2 cannot trade: they are armed, but NinjaTrader does not list them/.test(r.text) && r.text.includes('Control Center > Connections')
    && r.text.includes('Accounts tab') && r.text.includes('BOTS_BACK.bat') && r.text.includes('ask Claude for the next click: they need the keep-alive trade before 4:05 PM ET today (MFFU\'s last day is Tue Dec 22)')
    && /\n1\. .*\n2\. .*\n3\. /.test(r.text) && r.text.includes('The bot itself is fine (Bot ON, 5/5 armed'), r.text);
  check('b1. $ at stake: 2 evals, $194.40 of fees (the owner\'s Rapid EOD 25K price $97.20 x 2, never the list price)', r.text.includes('At stake: 2 evals, $194.40 of fees') && !r.text.includes('$162'), r.text);
  check('b1. say = a short spoken copy (no $ or > symbols), from = the PC report age + "same checks as the bot light", links = Bots HQ + MFFU center (this site only)',
    r.say && !/[$>]/.test(r.say) && /194 dollars 40 cents/.test(r.say) && r.from === 'PC report 3 min ago · same checks as the bot light' && sameSite(r)
    && /renaissance\/bots\.html$/.test(r.links[0].href) && r.links.some((l) => /mffu\.html$/.test(l.href)), { say: r.say, from: r.from, links: r.links });
  check('b1. request for Claude: ready to send, <= 400 chars, codes nt_missing + k7_unreachable, plain names only (no PC slot id, no account digits, BLITZ never)',
    r.request && r.request.text.length <= 400 && r.request.text.includes('Rapid EOD 25K + Rapid EOD 25K #2') && r.request.text.includes('Tue Dec 22')
    && JSON.stringify(r.request.codes) === '["nt_missing","k7_unreachable"]' && !/rapid2|mffu50k_eval|b25k_2|\d{4,}|MFFU[A-Z]{3,}|blitz/i.test(r.request.text)
    && !/blitz/i.test(r.text), r.request);
  const r2 = await ask(w, 'is anything broken?');
  check('b1. "is anything broken?" (no account named) finds the same two problems first and says the other three accounts are fine',
    probs(r2).map((f) => f.code).join() === 'nt_missing,k7_unreachable' && r2.findings.filter((f) => f.code === 'acct_ok').length === 3, r2.findings);
  const r3 = await ask(w, 'why isnt atlas trading');
  check('b1. a question about ATLAS (fine): ATLAS looks fine, what it waits for (its own card, not LIT\'s), the Rapids as one "Also:" line, never "Nothing is wrong"',
    /^ATLAS 25K looks fine: on, armed and listed in NinjaTrader/.test(r3.text) && r3.text.includes('EMA: done for today') && /\nAlso: Rapid EOD 25K and Rapid EOD 25K #2 cannot trade/.test(r3.text)
    && !r3.text.includes('Nothing is wrong') && !r3.findings.some((f) => f.code === 'all_ok'), r3.text);
}
// b1b. the REAL state now (Sun Dec 20 14:00 ET, a planned day off with the PC on, market closed): the Rapids still missing, last day Tue
{
  const w = world(SUN14, post(SUN14, { nt: { t: SUN14 - 180, a: NT3 }, k7rows: k7(NEAR), reporter: { market_open: false } }));
  const r = await ask(w, "why aren't the rapids trading?");
  check('b1b. Sunday (market closed, planned day, PC on): still bad because the 7-day last day is 2 days away; the hand trade is for Monday before 4:05 PM ET; the market note says NQ reopens Sun 6 PM ET',
    by(r, 'nt_missing').level === 'bad' && by(r, 'k7_unreachable', 'Rapid EOD 25K and Rapid EOD 25K #2').level === 'bad'
    && r.text.includes("before 4:05 PM ET tomorrow, Mon Dec 21 (MFFU's last day is Tue Dec 22)") && r.text.includes('NQ reopens Sun 6 PM ET') && by(r, 'market_closed').level === 'info', r.text);
}
// b2. NinjaTrader closed on a planned day off (Saturday, market closed): grey, no alarm, nothing to send
{
  const lite = post(SAT14, { reporter: { nt: false, market_open: false, problems: [] }, nt: undefined });
  const w = world(SAT14, lite);
  const r = await ask(w, 'why is the light grey?');
  const light = BL.model(BL.slim(lite), SAT14 - 180, SAT14, OFF);
  check('b2. NinjaTrader closed on a planned day off: the bot light\'s grey "Bot off today (your choice)"; findings planned_off + nt_closed + market_closed, all info; no request',
    light.lvl === 'idle' && light.planned && light.pcOn && codes(r, 'info').sort().join() === 'market_closed,nt_closed,planned_off' && !probs(r).length && r.request === null, { light: light.text, f: r.findings, req: r.request });
  check('b2. the words: your planned day off, your choice, no alarm, NQ reopens Sun 6 PM ET, nothing to fix', /^Today is one of your planned days off \(your choice\): the PC is on \(NinjaTrader closed\) and the market is closed, so no trades today and no alarm\. NQ reopens Sun 6 PM ET\. Nothing to fix\./.test(r.text), r.text);
  const w2 = world(SAT14, post(SAT14, { reporter: { nt: false, market_open: false }, nt: undefined, k7rows: k7(NEAR) }));
  const r2 = await ask(w2, 'why is the light grey?');
  check('b2. a planned day never hides a real deadline: a Rapid 3 days from MFFU\'s last day = warn "the keep-alive needs the PC on, the bot running and NinjaTrader open Mon Dec 21"',
    by(r2, 'k7_soon', 'Rapid EOD 25K and Rapid EOD 25K #2').level === 'warn' && r2.text.includes('The keep-alive needs the PC on, the bot running and NinjaTrader open Mon Dec 21 to do it') && r2.request, r2.text);
}
// b3. PC silent (3 h, not a planned day)
{
  const lite = post(MON10, { t: MON10 - 3 * 3600, reporter: { t: MON10 - 3 * 3600 } });
  const r = await ask(world(MON10, lite), "what's wrong?");
  check('b3. PC silent 3 h: pc_silent bad first; on, awake, online, signed in to Windows, then BOTS_BACK.bat; no per-account rows from an old report; a request with code pc_silent',
    r.findings[0].code === 'pc_silent' && r.findings[0].level === 'bad' && /^The PC has not reported for 3 h \(last heard Mon 7:00 AM ET\)/.test(r.text)
    && r.text.includes('signed in to Windows') && r.text.includes('BOTS_BACK.bat') && !r.findings.some((f) => /^(acct_ok|nt_missing|not_armed|room_)/.test(f.code))
    && r.request && r.request.codes.includes('pc_silent') && r.from === 'PC report 3 h ago · same checks as the bot light', r);
}
// b4. bot server down
{
  const lite = post(MON10, { reporter: { server: false, problems: ['bot_down'] }, pc_verdict: { code: 'DOWN' } });
  const r = await ask(world(MON10, lite), 'fix the bot');
  check('b4. bot server down: bot_down bad, "not answering", fix = at the PC double-click BOTS_BACK.bat (Telegram /restart cannot reach a stopped server); no account rows',
    r.findings[0].code === 'bot_down' && r.findings[0].level === 'bad' && r.text.startsWith('The bot server on the PC is not answering') && r.text.includes('1. At the PC, double-click BOTS_BACK.bat (Telegram /restart cannot reach a stopped server)')
    && !r.findings.some((f) => f.code === 'acct_ok') && r.request && r.request.codes[0] === 'bot_down', r);
}
// b4b (2026-12-26): BOTS_BACK.bat never comes without its warning: a bot he stopped comes back unarmed (no trade, no keep-alive), and the next click is Claude's
{
  const cases = { silent: post(MON10, { t: MON10 - 3 * 3600, reporter: { t: MON10 - 3 * 3600 } }), down: post(MON10, { reporter: { server: false, problems: ['bot_down'] }, pc_verdict: { code: 'DOWN' } }),
    missing: post(MON10, { nt: { t: MON10, a: NT3 } }) };
  for (const k of Object.keys(cases)) {
    const r = await ask(world(MON10, cases[k]), 'what do I fix?'), n = (r.text.match(/comes back unarmed/g) || []).length;
    check('b4b. ' + k + ': "double-click BOTS_BACK.bat" says once that a bot he stopped comes back unarmed with no keep-alive, then "ask Claude for the next click"; nothing about how to arm',
      /double-click BOTS_BACK\.bat/.test(r.text) && n === 1 && r.text.includes('not even the 7-day keep-alive: ask Claude for the next click') && !/type your phrase|START_BOT/i.test(r.text), { n, text: r.text });
  }
}
// b4c (2026-12-26): a trade that hangs or an emergency gets the owner manual's steps at once, without waiting for any PC report
{
  const yes = ['a trade is stuck', 'a trade is stuck what do i do', 'the pc is off and a trade is open', 'the pc is off and a trade is open what do I do', 'emergency', "it's an emergency", 'my position is stuck', 'the bot froze in a trade',
    'open trade and the internet died', 'ninjatrader crashed with a trade open', 'how do I flatten everything', 'get me out of this trade', 'the trade wont close'],
    no = ['what is my emergency fund', 'emergency savings', 'is a trade open', 'the pc is off', 'any trades open', 'when does the bot flatten', 'is the pc off and is any trade open', 'why is the bot stuck, no trades today', 'a kalshi trade is stuck',
      'how do I get out of trading', 'any emergency leads for the agency', 'how much did the open trade make'];
  check('b4c. a stuck trade, the PC off with a trade open, "emergency", flatten: ours; status questions, the emergency fund, Kalshi: not', yes.every((q) => FX.match(q) && FX.emergency(q)) && no.every((q) => !FX.emergency(q)),
    { missed: yes.filter((q) => !FX.match(q)), wrong: no.filter((q) => FX.emergency(q)) });
  const dead = { F: FX.createFixit({ feed: () => new Promise(() => {}), model: () => new Promise(() => {}), botlight: null, now: () => MON10, storage: memStore(), fetch: async () => { throw new Error('offline'); } }) }, t0 = Date.now();
  const r = await ask(dead, 'the pc is off and a trade is open');
  check('b4c. the steps: stop and target still work, do nothing first, FLATTEN on the safety page, else the Tradovate / MFFU app, never add a stop yourself, PC_DOCTOR.bat; no feed needed; a link to the full card',
    Date.now() - t0 < 1000 && r.text.startsWith("An open trade's stop and target sit at the broker. They still work if the PC, NinjaTrader or the internet dies.") && /Do nothing first/.test(r.text) && /FLATTEN \(tap twice\)/.test(r.text)
    && /Tradovate \/ MFFU app on the phone > the account > Flatten/.test(r.text) && /Never add a stop yourself/.test(r.text) && /PC_DOCTOR\.bat/.test(r.text) && r.findings[0].code === 'emergency' && r.links[0].href.endsWith('/renaissance/mffu.html#emergency')
    && !/guarantee|safe\b.*always/i.test(r.text), r);
}
// b5. all fine
{
  const w = world(MON10, post(MON10));
  const r = await ask(w, 'is anything broken?');
  console.log('     --- (b) all fine (Mon Dec 21 10:00 ET) ---\n' + r.text.split('\n').map((l) => '     | ' + l).join('\n') + '\n     say: ' + r.say);
  check('b5. all fine: no bad / warn, all_ok, every check listed as ok (PC, bot, NinjaTrader + its list, armed, bars, 7-day, room), no request',
    !probs(r).length && ['all_ok', 'pc_ok', 'bot_ok', 'nt_ok', 'armed_ok', 'bars_ok', 'k7_ok', 'room_ok'].every((c) => codes(r, 'ok').includes(c)) && r.request === null, r.findings);
  check('b5. the words say so plainly and list what was checked', /^Nothing is wrong: everything I can check is fine\. Bot ON, 5\/5 armed, NinjaTrader open and connected, listing every armed account, market open, price bars fresh, PC heard 3 min ago\./.test(r.text)
    && r.text.includes('7-day clocks fine (next MFFU deadline Fri Dec 25).') && /\nChecked: the PC report, the bot and its server, NinjaTrader and its account list/.test(r.text) && sameSite(r), r.text);
  const r2 = await ask(w, 'why no trades today?');
  check('b5. "why no trades today" with all fine: no trade yet = no setup yet + what LIT waits for (the PC\'s words, its account number cut out)',
    r2.text.includes('No trade yet just means no setup yet: Waiting for the London sweep ([account])') && !/…0000|MFFUEVBLDR/.test(r2.text), r2.text);
}
// b6. 7-day last day (Tue Dec 22, the Rapid's keep-alive off; all connected)
{
  const rows = k7({ ...FAR, rapid: '2026-12-15' }, { rapid: false });
  const r = await ask(world(TUE11, post(TUE11, { k7rows: rows })), 'check the bots');
  check('b6. 7-day last day, keep-alive off: k7_last_day bad, "today is MFFU\'s last day", fix = ask Claude for the next click before 4:05 PM ET today, $97.20 of fees at stake',
    by(r, 'k7_last_day', 'Rapid EOD 25K').level === 'bad' && r.text.startsWith("7-day rule: today is MFFU's last day for a trade on Rapid EOD 25K (no trade since Tue Dec 15). The keep-alive is off for it.")
    && r.text.includes('1. Ask Claude for the next click: it needs the keep-alive trade before 4:05 PM ET today.') && r.text.includes('At stake: 1 eval, $97.20 of fees') && r.request.codes[0] === 'k7_last_day', r.text);
  const r2 = await ask(world(TUE11, post(TUE11, { k7rows: k7({ ...FAR, rapid: '2026-12-15' }) })), 'check the bots');
  check('b6. keep-alive on: warn, it trades 1 micro by itself 3:33-3:48 PM ET; Claude only if no fill by 3:50 PM ET',
    by(r2, 'k7_last_day').level === 'warn' && r2.text.includes('The keep-alive should trade 1 micro by itself between 3:33-3:48 PM ET') && r2.text.includes('If there is no keep-alive fill by 3:50 PM ET, ask Claude for the next click at once: it needs the keep-alive trade before 4:05 PM ET today'), r2.text);
  const r3 = await ask(world(TUE1630, post(TUE1630, { k7rows: rows })), 'check the bots');
  check("b6. past 4:05 PM ET on the last day: no hand-trade time promised; check MFFU's dashboard and send it to Claude", r3.text.includes("Check the account in MFFU's dashboard, then send this to Claude.") && !r3.text.includes('before 4:05 PM ET today'), r3.text);
}
// b7. an account on but not armed
{
  const r = await ask(world(MON10, post(MON10, { ar: { lit: [1, 1], b25k_2: [1, 1], atlas: [1, 0], rapid: [1, 1], rapid2: [1, 1] } })), "why isn't atlas trading");
  const f = by(r, 'not_armed', 'ATLAS 25K');
  check('b7. ATLAS on but not armed: not_armed warn; "on but not armed"; arming stays his, JARVIS never arms; a request with code not_armed; light amber 4/5 armed',
    f && f.level === 'warn' && r.text.startsWith('ATLAS 25K is on but not armed, so the bot will not trade it.') && f.fix.includes('JARVIS never arms an account')
    && r.request && r.request.codes.join() === 'not_armed' && r.text.includes('The bot itself is fine (Bot ON, 4/5 armed'), r);
}
// b8. more of the bot light's checks
{
  const stale = await ask(world(MON10, post(MON10, { reporter: { problems: ['feed_stale'] }, pc_verdict: { code: 'FEED' } })), 'why is the light amber');
  check('b8. bars stale in the session: bars_stale bad, fix = re-add LE_BarFeed on the MNQ 5-minute chart', stale.findings[0].code === 'bars_stale' && stale.text.includes('re-add LE_BarFeed on the MNQ 5-minute chart'), stale.text);
  const disc = await ask(world(MON10, post(MON10, { reporter: { nc: 0 } })), 'is NinjaTrader ok?');
  check('b8. NinjaTrader open but not connected: nt_disconnected bad, fix = Control Center > Connections', disc.findings[0].code === 'nt_disconnected' && disc.text.includes('Control Center > Connections'), disc.text);
  const closed = await ask(world(MON10, post(MON10, { reporter: { nt: false, problems: ['nt_down'] }, nt: undefined })), 'is NinjaTrader connected');
  check('b8. NinjaTrader closed in the session (BANK n11 asks this): nt_closed bad, the words say NinjaTrader, fix = open it and log in', closed.findings[0].code === 'nt_closed' && closed.findings[0].level === 'bad'
    && closed.text.startsWith('NinjaTrader is closed on the PC, so no order can go out.') && closed.text.includes('open NinjaTrader and log in'), closed.text);
  const room = await ask(world(MON10, post(MON10, { pc: { glance: { bots: [{ id: 'b25k_2', room: 80, mll: 1000 }, { id: 'rapid', room: 240, mll: 1000 }] } } })), 'why no trades on the 25k #2');
  check('b8. room near the floor: Zlarior 25K #2 $80 = room_stuck (smallest size or none, a safety stop), Rapid $240 = room_low (sized down); nothing to fix, so no request',
    by(room, 'room_stuck', 'Zlarior 25K #2') && by(room, 'room_low', 'Rapid EOD 25K') && room.text.startsWith('Zlarior 25K #2 has only $80 of room left above its floor') && room.request === null, room.findings);
  const late = await ask(world(MON10, post(MON10, { t: MON10 - 23 * 60, reporter: { t: MON10 - 23 * 60 } })), "what's wrong");
  check('b8. PC check-in late (23 min, posts every 10): pc_late warn, usually a slow post, no request', late.findings[0].code === 'pc_late' && late.findings[0].fix.includes('Usually just a slow post') && late.request === null, late.findings[0]);
  const none = await ask(world(MON10, null, { noFeed: true, noModel: true }), "what's wrong");
  check('b8. no PC report on the phone: no_report warn, check the signal / the PC may be off', none.findings[0].code === 'no_report' && none.text.includes('No PC report has reached this phone yet') && none.from.startsWith('No PC report yet'), none);
  const ntq = await ask(world(MON10, post(MON10, { t: MON10 - 3 * 3600, reporter: { t: MON10 - 3 * 3600 } })), 'is NinjaTrader connected');
  const ntq2 = await ask(world(MON10, null, { noFeed: true, noModel: true }), 'is ninjatrader ok');
  check("b8. a NinjaTrader question (BANK n11) always gets NinjaTrader's own state first, even when the cause is the PC (silent / no report)",
    ntq.text.startsWith('NinjaTrader: unknown while the PC is silent (its last report said open).\nThe PC has not reported for 3 h') && ntq.say.startsWith('NinjaTrader: unknown')
    && ntq2.text.startsWith('NinjaTrader: unknown until the PC reports.\nNo PC report has reached this phone yet'), [ntq.text, ntq2.text]);
  const nobl = await ask(world(MON10, post(MON10), { botlight: null }), "what's wrong");
  check('b8. the bot light file missing: an honest "cannot run the checks" with a Bots HQ link, never a guess', nobl.findings[0].code === 'no_checks' && nobl.text.startsWith('I cannot run the bot checks right now') && sameSite(nobl), nobl);
  const stop = await ask(world(MON10, post(MON10, { stop: [MON10 - 200, 'stopped on the PC (STOP_BOT) by MFFUEVBLDR…0000 owner@example.com'], pc: { running: false } })), 'why is the bot off');
  check("b8. the bot's own stop post: bot_stopped bad with the PC's words, its account number and email cut out", stop.findings[0].code === 'bot_stopped' && stop.text.includes('stopped on the PC (STOP_BOT)')
    && !/…0000|MFFUEVBLDR|owner@example\.com/.test(stop.text + JSON.stringify(stop.request)), stop.text);
  const BL2 = { ...BL, state: () => ({ core: BL.slim(post(MON10, { reporter: { t: MON10 - 30, server: false, problems: ['bot_down'] }, t: MON10 - 30 })), heardT: MON10 - 30, ext: {}, mode: 'live' }) };
  const fresh = await ask(world(MON10, post(MON10), { botlight: BL2 }), "what's wrong");
  check("b8. the page's live light (ntfy's stream) heard a newer post than the feed: its state wins (bot down 30 s ago)", fresh.findings[0].code === 'bot_down' && fresh.from.startsWith('PC report just now'), fresh.findings[0]);
}

/* ------------------------------------------------------------------------------------------------ c. send() */
{
  const calls = [];
  const okFetch = async (url, init) => { calls.push({ url, init }); return { ok: true, status: 200, json: async () => ({}) }; };
  const st = memStore();
  const w = world(MON10, post(MON10), { fetch: okFetch, storage: st, inbox: { ntfy: 'https://ntfy.sh', topic: 'fixture-jarvis-inbox-0123456789abcdef' } });
  const r1 = await w.F.send('Rapid EOD 25K + Rapid EOD 25K #2: armed but not in NinjaTrader', ['nt_missing', 'k7_unreachable']);
  const b1 = calls.length ? JSON.parse(calls[0].init.body) : {};
  check('c. send(): one POST to https://ntfy.sh/<inbox topic>, body {kind: jarvis-req, v: 1, t, text, codes, page: jarvis} and nothing else',
    r1.ok === true && !r1.dup && calls.length === 1 && calls[0].url === 'https://ntfy.sh/fixture-jarvis-inbox-0123456789abcdef' && calls[0].init.method === 'POST'
    && JSON.stringify(Object.keys(b1).sort()) === '["codes","kind","page","t","text","v"]' && b1.kind === 'jarvis-req' && b1.v === 1 && b1.t === MON10 && b1.page === 'jarvis'
    && JSON.stringify(b1.codes) === '["nt_missing","k7_unreachable"]', { r1, calls, b1 });
  const r2 = await w.F.send('  Rapid EOD 25K + Rapid EOD 25K #2: armed but not in NinjaTrader ', ['nt_missing']);
  check('c. the same text again within 1 hour = {ok: true, dup: true}, nothing posted', r2.ok === true && r2.dup === true && calls.length === 1, r2);
  for (let i = 2; i <= 5; i++) await w.F.send(`request number ${i}`, []);
  const s5 = w.F.sentToday();
  const r6 = await w.F.send('request number 6', []);
  check("c. at most 5 a day on this phone (localStorage 'jarvis.req.log'): the 6th = {ok: false, error}, nothing posted; sentToday() = 5 sent, 0 left",
    calls.length === 5 && r6.ok === false && /5 requests today/.test(r6.error) && s5.n === 5 && s5.left === 0 && s5.max === 5 && st.getItem('jarvis.req.log') && JSON.parse(st.getItem('jarvis.req.log')).length === 5, { r6, s5, n: calls.length });
  w.set(MON10 + 24 * 3600);
  const r7 = await w.F.send('request number 6', []);
  check('c. the next New York day: allowed again', r7.ok === true && !r7.dup && calls.length === 6 && w.F.sentToday().n === 1, { r7, n: calls.length });
  w.set(MON10 + 24 * 3600 + 61 * 60);
  const r8 = await w.F.send('request number 6', []);
  check('c. the same text after 61 minutes is a new request (posted)', r8.ok === true && !r8.dup && calls.length === 7, r8);
  const long = await w.F.send('x '.repeat(600) + ' MFFUEVBLDR…0000 owner@example.com 12345678 gsk_abcdefghijklmnopqrstuvwxyz0123 AIzaSyA1234567890abcdefghijklmnop', ['ok_code', 'Bad Code!', ...Array.from({ length: 20 }, (_, i) => 'c' + i)]);
  const bl = JSON.parse(calls[calls.length - 1].init.body);
  check('c. the body is capped (text <= 400 chars, <= 12 codes, only a-z0-9_ codes)', long.ok && bl.text.length <= 400 && bl.codes.length === 12 && !bl.codes.includes('Bad Code!'), { len: bl.text.length, codes: bl.codes });
  const r9 = await w.F.send('Account MFFUEVBLDR…0000 broke, email owner@example.com, number 12345678, key gsk_abcdefghijklmnopqrstuvwxyz0123 and AIzaSyA1234567890abcdefghijklmnop', []);
  const b9 = calls[calls.length - 1].init.body;
  check('c. nothing private leaves the phone: an account number, an email, a long number, a key-like token are cut out of the text', r9.ok && !/…0000|MFFUEVBLDR|owner@example|12345678|gsk_|AIza/.test(b9), b9);
  const n0 = calls.length;
  const fail = world(MON10, post(MON10), { fetch: async () => { throw new Error('offline'); }, inbox: { ntfy: 'https://ntfy.sh', topic: 'fixture-jarvis-inbox-0123456789abcdef' } });
  const f1 = await fail.F.send('a request that fails', []);
  check('c. a network failure = {ok: false, error} and is not counted (the retry is allowed)', f1.ok === false && /reach the inbox/.test(f1.error) && fail.F.sentToday().n === 0, f1);
  const busy = world(MON10, post(MON10), { fetch: async () => ({ ok: false, status: 429 }), inbox: { ntfy: 'https://ntfy.sh', topic: 'fixture-jarvis-inbox-0123456789abcdef' } });
  const f2 = await busy.F.send('a request that is refused', []);
  check('c. ntfy busy (429) = {ok: false, error: busy}', f2.ok === false && /busy/.test(f2.error) && busy.F.sentToday().n === 0, f2);
  const evil = world(MON10, post(MON10), { fetch: okFetch, inbox: { ntfy: 'https://evil.example', topic: 'x' } });
  const f3 = await evil.F.send('to another host', []);
  check('c. an inbox on any host but https://ntfy.sh is refused (nothing posted)', f3.ok === false && calls.length === n0, f3);
  const served = [];
  const fileFetch = async (url, init) => { served.push(url); if (/fixit_feed\.json$/.test(url)) return { ok: true, json: async () => INBOX }; return okFetch(url, init); };
  const def = world(MON10, post(MON10), { fetch: fileFetch });
  const f4 = await def.F.send('with the real fixit_feed.json', ['all_ok']);
  check('c. default inbox = ./fixit_feed.json next to fixit.js: posts to its real topic', f4.ok && served[0] === pathToFileURL(path.join(WEB, 'jarvis', 'fixit_feed.json')).href && calls[calls.length - 1].url === `https://ntfy.sh/${INBOX.topic}`, { f4, served, last: calls[calls.length - 1].url });
  const broken = { getItem: () => { throw new Error('private'); }, setItem: () => { throw new Error('private'); } };
  const priv = world(MON10, post(MON10), { fetch: okFetch, storage: broken, inbox: { ntfy: 'https://ntfy.sh', topic: 'fixture-jarvis-inbox-0123456789abcdef' } });
  for (let i = 0; i < 6; i++) await priv.F.send('private mode ' + i, []);
  const p7 = await priv.F.send('private mode 0', []);
  check('c. storage blocked (private mode): sends still work, the limits hold for this visit (5, then refused; a repeat = dup)', priv.F.sentToday().n === 5 && p7.dup === true, priv.F.sentToday());
}

/* ------------------------------------------------------------------------------------------------ d. static + no action words */
const hosts = [...new Set(SRC.match(/https?:\/\/[^\s'"`)<>\\]+/g) || [])];
check('d. fixit.js: no outside host but ntfy.sh (the inbox); every page link is this site', JSON.stringify(hosts) === '["https://ntfy.sh"]', hosts);
check('d. fixit.js: text only (no innerHTML / outerHTML / insertAdjacentHTML / document.write / eval / new Function), ES2020 (no lookbehind)',
  !/innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function/.test(SRC) && !/\(\?<[=!]/.test(SRC), '');
check("d. fixit.js: its one POST is send()'s to the inbox; no PC address (:8444, /api/), no arm / order / kill / size endpoint",
  (SRC.match(/method: 'POST'/g) || []).length === 1 && !/:8444|\/api\/|\/arm\b|\/order|\/kill|\/flatten|\/size/.test(SRC), '');
const ACTION = /\b(re-?arm|arm) (it|them|the|your|this|that|each|both|all|atlas|rapid|zlarior)\b|\btype (the |your )?(live )?phrase|I ACCEPT|live phrase|(change|raise|lower|increase|decrease) (the )?(siz|contracts|micros)|size (it )?up|place (an? )?(order|trade|market order)|buy \d|sell \d|KEEPALIVE_ON|GO_LIVE|START_BOT/i;
const words = replies.map((r) => [r.text, r.say, ...r.findings.map((f) => f.fix + ' ' + f.text), r.request ? r.request.text : ''].join('\n')).join('\n');
check(`d. no reply (${replies.length} of them) tells him to arm, type the live phrase, change sizing or place an order, the keep-alive trade included (12-25): that is "ask Claude for the next click"`,
  !ACTION.test(words) && !/\bby hand\b/i.test(words) && /ask Claude for the next click/i.test(words), (words.match(ACTION) || words.match(/.{40}by hand/i) || [])[0]);
check('d. BLITZ (the hidden paper bot) is never named in any reply', !/blitz/i.test(words), '');
check('d. findings: one per problem (the same code is never repeated for the same account), every bad / warn one has its own sentence',
  replies.every((r) => r.findings.every((f, i, a) => a.findIndex((x) => x.code === f.code && x.who === f.who) === i && (f.level === 'ok' || f.level === 'info' || f.text.length > 30))),
  replies.flatMap((r) => r.findings.filter((f, i, a) => !(a.findIndex((x) => x.code === f.code && x.who === f.who) === i && (f.level === 'ok' || f.level === 'info' || f.text.length > 30)))));
check('d. every reply: intent fixit, text + say + from, findings {code, level, who, text, fix} with known codes and levels, request null or {text <= 400, codes}',
  replies.every((r) => r.intent === 'fixit' && r.text && r.say && r.from && Array.isArray(r.findings) && r.findings.every((f) => FX.CODES[f.code] && /^(bad|warn|info|ok)$/.test(f.level)
    && JSON.stringify(Object.keys(f)) === '["code","level","who","text","fix"]') && (r.request === null || (r.request.text.length <= 400 && Array.isArray(r.request.codes)))), '');
check('d. fixit_feed.json: the free ntfy.sh, topic olympus-jarvis-inbox-<16 hex>, a note that says anyone can post (unverified)',
  INBOX.ntfy === 'https://ntfy.sh' && /^olympus-jarvis-inbox-[0-9a-f]{16}$/.test(INBOX.topic) && /unverified/.test(INBOX.note) && /anyone can post/.test(INBOX.note), INBOX);

const passed = results.filter(Boolean).length;
console.log(`${passed}/${results.length} passed`);
process.exit(passed === results.length ? 0 : 1);
