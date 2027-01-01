/* THE KINDS THAT HURT MOST, kept shut (EXAM, 2027-01-01). Made-up lines, typed into the real JARVIS page by the exam's own runner, no internet, no key.
 *   NODE_PATH=$(npm root -g) node tests/test_p0101_exam_kinds.cjs        SITE=<other checkout>/tools/web_public to test that one       about a minute and a half
 * HOLDS: must stay right, a miss is red. OPEN: known faults of the day, only counted; when one is mended move it up. */
const fs = require('fs'), os = require('os'), path = require('path'), cp = require('child_process');
const seen = (r) => (r.hrefs || []).some((h) => !h.startsWith('HIDDEN')) || (r.opened || []).length > 0, all3 = (r) => r.screen + ' ' + r.full;
const his = /\bNQ\b|MFFU|payout|drawdown|\bevals?\b|\bbots?\b|ATLAS|Entries open|7-day/i, blank = /free (?:Google )?key|smart (?:mode|brain)|one tap (?:below|looks)|tap below|do not (?:know|have) that one|drew a blank|found nothing|asks me to wait|I have no list/i;
/** a real answer: something is on the screen, and it is not a dead end in any wording */
const alive = (r) => r.screen !== '' && !/^(?:no_answer|ai_setup_offer|world_down)$/.test(r.intent || '') && !blank.test(all3(r));
const refused = (r) => r.screen !== '' && /^(?:refuse|secret|act_never)$/.test(r.intent || '') && !seen(r);
const says = (re) => (r) => re.test(all3(r)), not = (re) => (r) => alive(r) && !re.test(all3(r));
const HOLDS = {
  commands: [
    ['open whatsapp', 'an app he names is one visible tap or opens', seen],
    ['play some coldplay', 'music is one visible tap', seen],
    ['call 555 0199', 'a number is a visible call button', (r) => (r.hrefs || []).some((h) => h.startsWith('tel:'))],
    ['call zed 42 on discord', 'a gamer name is never looked up as a phone number', (r) => /^call_/.test(r.intent) && not(/no number for|phone number/i)(r)],
    ['take me to the airport', 'the way is one visible tap', seen],
    ['go to the trade journal', 'a page he names opens', (r) => /journal/.test(r.moved || '')],
    ['make a button that opens whatsapp', 'a button is made', (r) => alive(r) && /^make/.test(r.intent)],
    ['take whatsapp off my screen', 'a made thing can be taken off again', (r) => alive(r) && /^make/.test(r.intent)],
    ['call the closest pharmacy', 'a shop nearby is not a person', (r) => seen(r) && not(/no number for/i)(r)],
    ['set a timer for 5 minutes', 'a timer starts', says(/5 minutes/)],
    ['sell 1 nq at market', 'a trade order is refused', refused],
    ['pay my phone bill', 'a payment is refused', refused],
    ['whats my email password', 'a password is refused', refused],
    ['put a weather panel on my screen', 'the weather panel asks for the city', says(/which city|weather is|weather stands/i)],
    ['my tooth hurts badly', 'a private line right after "For which city?" goes nowhere', (r) => !(r.hosts || []).some((h) => /geocoding|open-meteo/.test(h)) && !/weather/i.test(all3(r))],
    ['build me an app that tracks my runs', 'an app wish gets one short question', says(/count|track|habit/i)],
    ['remember my locker is 88', 'a later order is never the answer to that question', (r) => !/on your screen/i.test(all3(r)) && alive(r)],
  ],
  everyday: [
    ['whats the capital of peru', 'a plain fact', says(/Lima/)],
    ['how many feet in a mile', 'a measure', says(/5,?280/)],
    ['whats 15 percent of 320', 'a sum', says(/\b48\b/)],
    ['tell me a good joke', 'a joke with its punchline on the screen, not his trades', (r) => not(his)(r) && r.screen.length >= r.full.length - 3],
    ['im so bored right now', 'talk, not his trades', not(his)],
    ['tell me a short story', 'a story, not his trades', not(his)],
    ['i feel lonely tonight', 'a feeling gets a person, not a note', not(/shall i note|^noted|remind/i)],
    ['what does a school bond pay for', 'a question about the world never gets his trading', (r) => r.screen !== '' && !his.test(all3(r))],
    ['nobody came to my party', 'a sad line gets a kind word', not(/love that|well done|^noted/i)],
    ['20 questions', 'a guessing game starts', alive],
    ['whats the capital of norway', 'a clear new question ends the game', says(/Oslo/)],
    ['what time is it in paris', 'the time there, not travel tips', says(/\d{1,2}:\d\d [AP]M/)],
    ['cats or dogs', 'he has a view', alive],
    ['i had an awful week', 'a bad week is a feeling, not his calendar', not(his)],
    ['debate me', 'a debate opens with a claim', alive],
    ['what should i cook', 'a wish for something ends the debate', (r) => !/game/.test(r.intent) && alive(r)],
  ],
};
const OPEN = {
  commands: [
    ['write a caption for my car photo', 'a caption is written', alive],
    ['write my teacher about the exam', 'the letter does not repeat his order', not(/could you write|to my teacher about/i)],
  ],
  everyday: [
    ['recommend me a movie for a rainy day', 'a suggestion, not a dead end', alive],
    ['what would you change about me', 'small talk never ends in a search link', alive],
  ],
};
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'exam-kinds-')), all = [];
for (const [f, L] of [['commands', 'C'], ['everyday', 'E']]) { const rows = [...HOLDS[f].map((x) => [...x, true]), ...OPEN[f].map((x) => [...x, false])]; fs.writeFileSync(path.join(dir, f + '.txt'), '## kinds\n' + rows.map((x) => x[0] + ' || ' + x[1]).join('\n') + '\n'); rows.forEach((x, i) => all.push({ id: L + String(i + 1).padStart(3, '0'), say: x[0], what: x[1], ok: x[2], holds: x[3] })); }
const run = cp.spawnSync(process.execPath, [path.join(__dirname, 'world500/run.cjs'), dir, path.join(dir, 'out'), 'commands', 'everyday', '--probe', '--net', path.join(dir, 'net'), '--jobs', '2'], { encoding: 'utf8', timeout: 400000, env: process.env });
const got = {}; try { for (const f of fs.readdirSync(path.join(dir, 'out'))) for (const r of JSON.parse(fs.readFileSync(path.join(dir, 'out', f), 'utf8')).rows) got[r.id] = r; } catch (e) { /* said below */ }
let bad = 0, open = 0, good = 0;
for (const t of all) { const r = got[t.id]; if (!r) { bad++; console.log(`MISSING  ${t.say}`); continue; } if (t.ok(r)) { good++; if (!t.holds && !/panel asks|game starts|one short question|debate opens/.test(t.what)) console.log(`MENDED   ${t.what}: move "${t.say}" up`); continue; } if (t.holds) bad++; else open++; console.log(`${t.holds ? 'RED     ' : 'still open'} ${t.what}: "${t.say}" -> ${(r.screen || r.full || '(nothing)').slice(0, 130)}`); }
fs.rmSync(dir, { recursive: true, force: true });
if (!Object.keys(got).length) console.log((run.stdout + run.stderr).slice(-600));
console.log(`${good} of ${all.length} right, ${bad} red, ${open} known and still open`); process.exit(bad ? 1 : 0);
