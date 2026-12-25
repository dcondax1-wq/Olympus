// What an answer looks like (renaissance/jarvis-figure.js, hearts 11 + 12):   node tests/test_jarvis_figure.mjs   (1 s, no network)
//   the figure is copied out of the answer, never made up; both odds are shown, never only the good one; a "no data" answer draws nothing
import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), { figureOf: F, sourcesOf: S } = await import(pathToFileURL(path.join(HERE, '..', 'tools', 'web_public', 'renaissance', 'jarvis-figure.js')).href);
let ok = 0, bad = 0; const check = (n, c, x) => { c ? ok++ : bad++; console.log(`${c ? 'PASS' : 'FAIL'} ${n}${c ? '' : '  -> ' + JSON.stringify(x)}`); };
const near = (a, b) => Math.abs(a - b) < .002, is = (n, t, f) => { const r = F(t); check(n, !!f(r || {}), r); };
is('room left: a ring filled to $274 of $1,000, tight', "Zlarior 25K #2 has $274 of its $1,000 room left: tight.\nTrading is paused.", (r) => r.kind === 'ring' && r.lines[0] === '$274' && r.cap === 'of $1,000' && near(r.f, .274) && r.low);
is('payout: $921 to go, the ring at $429 of $1,350', 'ATLAS is $921 from its first payout.\nIt shows +$429; MFFU pays $250 at $1,350.', (r) => r.kind === 'ring' && r.lines[0] === '$921' && r.cap === 'to go' && near(r.f, 429 / 1350));
is('odds: the good and the bad market, both', 'ATLAS funded, first payout by Jan 31: 39 in 100 in a market like 2026, 9 in 100 in one like 2021-25.', (r) => r.lines[0] === '9–39%' && near(r.f, .39) && near(r.g, .09));
is('deadline: the day and how many', '2 accounts need a trade by Mon Dec 28.\nNeeds the bot on.', (r) => r.lines.join('|') === 'Mon Dec 28|2 accounts');
is('news: the time and the day', 'Next high-impact news: FOMC minutes (Dec meeting), Wed Dec 30 at 2:00 PM ET.', (r) => r.lines.join('|') === '2:00 PM|Wed Dec 30');
is('market hours', 'NQ market closed · Christmas · opens Sunday 6:00 PM ET (in 2 days).', (r) => r.lines.join('|') === '6:00 PM|Sunday');
is('a loss is pink', 'Zlarior 50K this week: -$184.80.', (r) => r.lines[0] === '-$184.80' && r.low === true);
is('a price keeps no comma behind it', 'NQ is at 28,075, up 195 points.', (r) => r.lines[0] === '28,075' && !r.low);
is('an index', 'VIX: 15.68 (15-20), -9.6% today.', (r) => r.lines[0] === '15.68');
is('accounts: the room of each as bars', '5 accounts: 1 funded, 4 evals.\nZlarior 50K: $51,238, $1,762 to pass, $1,159 room\nATLAS funded: +$429, $921 to the first payout, $546 room\nZlarior 25K #2: $25,155, $1,345 to pass, $274 room\nRapid EOD 25K #2: $24,886, $1,614 to pass, $866 room', (r) => r.kind === 'bars' && r.rows.map((x) => x.n + x.t).join('|') === '50K$1,159|ATLAS$546|25K #2$274|Rapid #2$866');
for (const t of ['', null, 'I could not answer that one.', 'No NQ price in the live feed right now.', "I can't read your files right now."]) check('nothing drawn for: ' + t, F(t) === null, F(t));
const ANY = ['Money page: paid $0, spent $392.20.', 'Dealer gamma (GEX) Thu Dec 24: +5.06 bn per 1% move.', 'Twin days: 12 of 20 closed higher, 60% of them.', 'You have $1,159 of your $2,000 room.', 'Fed minutes Wed Dec 30 at 2:00 PM ET'];
for (const t of ANY) { const r = F(t); check('every character comes from the answer: ' + t.slice(0, 34), !r || r.lines.every((l) => l.split(' ').every((w) => t.includes(w))), r); }
check('source: name and age', JSON.stringify(S("The PC's last report, Wed Dec 23, 3:11 PM ET")) === '[{"n":"The PC\'s last report","a":"Wed Dec 23, 3:11 PM ET"}]', S("The PC's last report, Wed Dec 23, 3:11 PM ET"));
check('two sources', S('Your Planner and the news calendar').map((x) => x.n).join('|') === 'Your Planner|The news calendar', S('Your Planner and the news calendar'));
check('brackets dropped, the age kept', JSON.stringify(S('Gamma (SqueezeMetrics free GEX file) · data to Thu Dec 24')) === '[{"n":"Gamma","a":"data to Thu Dec 24"}]', S('Gamma (SqueezeMetrics free GEX file) · data to Thu Dec 24'));
check('no source, no label', S('').length === 0);
console.log(`${ok}/${ok + bad} passed`); process.exit(bad ? 1 : 0);
