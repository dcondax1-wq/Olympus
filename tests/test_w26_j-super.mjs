/* The supercomputer's live screens (wave 12-26, renaissance/super-data.js, super-draw.js, super-ears.js): every number on a screen is the file's own, the market clock, the hours of the
 * wall, what he can say, and ears that throw away everything without his name.   node tests/test_w26_j-super.mjs   (no browser, no network) */
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'web_public'), R = path.join(root, 'renaissance');
const S = await import(path.join(R, 'super-data.js')), { DRAW, LIVE } = await import(path.join(R, 'super-draw.js'));
let n = 0, bad = 0; const ok = (c, t) => { n++; if (!c) { bad++; console.log('[FAIL]', t); } };
const D = {}; for (const [k, f] of Object.entries(S.FILES)) D[k] = JSON.parse(fs.readFileSync(path.join(root, f), 'utf8'));
D.five = [{ name: 'A', balance: 100, toGo: 900, goal: 1000, goalWord: 'to pass', room: 300 }, { name: 'B', balance: 1, toGo: 400, goal: 1000, goalWord: 'to first payout', room: 700 }];
D.my = { min: 1050, events: [{ title: 'Gym', start: '18:00', end: '19:00' }], tasks: [{ title: 'Call the bakery', done: false }, { title: 'Clean', done: true }] };
const at = (s) => Date.parse(s), NOW = at('2026-12-26T17:30:00-05:00'), M = Object.fromEntries(S.SCREENS.map((s) => [s.id, s.model(D, NOW)]));

/* the numbers */
for (const s of S.SCREENS) { const m = M[s.id]; ok(m.ok && m.big && m.line && m.mean && m.not && m.src, s.id + ' is complete'); ok(!/undefined|NaN|null|—/.test(m.big + m.line + m.mean + m.not + S.stamp(m, NOW)), s.id + ' reads clean: ' + m.line); ok(typeof DRAW[s.id] === 'function', s.id + ' has a picture'); }
ok(M.accounts.big === '$400' && /B is the closest/.test(M.accounts.line) && /Least room: A, \$300/.test(M.accounts.line), 'accounts: ' + M.accounts.line);
ok(M.move.big === S.usd(Math.round(D.vol.expected.pts) * 2), 'the expected move is the file\'s points x $2');
const nq = D.daily.nq.rows, a = nq[nq.length - 1], b = nq[nq.length - 2]; ok(M.nq.line.includes(S.pts(a[4])) && M.nq.big.replace(/[+,]/g, '') === String(a[4] - b[4]), 'NQ\'s change is close minus close');
ok(M.grade.big === `${D.grade.right} of ${D.grade.calls}` && M.gamma.big.includes(S.pts(D.gamma.last.gex, 1)) && M.rates.big === D.rates.summary.y10.toFixed(2) + '%', 'grade, gamma, rates are the files\' own');
ok(M.research.big === `${D.research.counts.rejected} of ${D.research.counts.rejected + D.research.counts.kept}`, 'research counts');
for (const s of S.SCREENS) { let e = null; try { e = s.model({}, NOW); } catch (x) { ok(false, s.id + ' breaks with no files: ' + x.message); } if (e && !['clock', 'systems'].includes(s.id)) ok(!e.ok && /needs/.test(e.line) && !/\d{3}/.test(e.big), s.id + ' says what it needs when the file is missing'); }
for (const m of Object.values(M)) ok(!/\b(buy|sell now|go long|go short|arm |size up|live phrase)\b/i.test(m.line + m.mean), 'no trade advice: ' + m.line);

ok(M.day.big === '1 to do' && /Next: Gym at 6:00 PM\. First task: Call the bakery/.test(M.day.line) && S.byId('day').private, 'my day: ' + M.day.line); const wk = D.weeks.weeks.slice().sort((x, y) => (x.key < y.key ? -1 : 1)).pop(); ok(M.weeks.big === S.usdc(wk.totals.usd, true), 'the week is the file\'s own total');

/* the pictures: every one paints, big and small, half way and done, and never outside a sane place */
const calls = { n: 0, bad: 0 }, grad = { addColorStop() {} }; globalThis.Path2D = class { constructor() {} moveTo() {} lineTo() {} };
const G = new Proxy({}, { get: (t, k) => (k in t ? t[k] : k === 'measureText' ? (s) => ({ width: String(s).length * 8 }) : k === 'createLinearGradient' ? () => grad : (...x) => { calls.n++; if (x.some((v) => typeof v === 'number' && !Number.isFinite(v))) calls.bad++; }), set: (t, k, v) => { t[k] = v; return true; } });
for (const id of Object.keys(DRAW)) for (const big of [false, true]) for (const p of [.01, .5, 1]) { const c0 = calls.bad; try { DRAW[id](G, big ? 900 : 300, big ? 420 : 120, M[id].d, { big, p, fs: 14 }); } catch (e) { ok(false, `${id} big=${big} p=${p}: ${e.message}`); } ok(calls.bad === c0, `${id} big=${big} p=${p}: only real numbers reach the canvas`); }
ok(calls.n > 3000 && LIVE.has('clock'), 'the pictures draw: ' + calls.n + ' strokes');

/* the market clock */
const off = S.daysOff(D.vol), open = (t) => S.session(at(t), off);
ok(!open('2026-12-26T12:00:00-05:00').open && open('2026-12-26T12:00:00-05:00').at === 'Sun 6:00 PM', 'Saturday: shut until Sunday 6 PM');
ok(open('2026-12-28T10:00:00-05:00').part === 'New York' && open('2026-12-28T17:30:00-05:00').open === false && open('2026-12-28T18:05:00-05:00').part === 'Asia' && open('2026-12-29T03:00:00-05:00').part === 'London', 'the parts of a day');
ok(!S.session(at('2026-12-25T10:00:00-05:00'), { shut: new Set(['2026-12-25']), short: new Set() }).open && !S.session(at('2026-12-24T14:00:00-05:00'), { shut: new Set(['2026-12-25']), short: new Set(['2026-12-24']) }).open, 'Christmas shut, the short day before stops early');
ok(S.session(at('2026-07-06T10:00:00-04:00')).part === 'New York', 'summer time');

/* the wall's day */
const P = (t) => S.programme(at(t), off).id;
ok(P('2026-12-28T08:00:00-05:00') === 'morning' && P('2026-12-28T11:00:00-05:00') === 'day' && P('2026-12-28T18:00:00-05:00') === 'evening' && P('2026-12-28T23:30:00-05:00') === 'night' && P('2026-12-26T12:00:00-05:00') === 'weekend', 'the hour picks the screens');
for (const t of ['2026-12-28T08:00:00-05:00', '2026-12-28T11:00:00-05:00', '2026-12-28T18:00:00-05:00', '2026-12-26T12:00:00-05:00']) ok(S.programme(at(t), off).list.every((id) => S.byId(id) && !S.byId(id).private), 'only screens that exist, never a private one');

/* what he can say */
const says = { 'show me gamma': ['open', 'gamma'], 'JARVIS, show my accounts': ['open', 'accounts'], 'hey jarvis open the market clock please': ['open', 'clock'], 'Show me the price levels': null, 'show me the key levels': ['open', 'levels'], 'put up the news': ['open', 'news'], 'show me order flow': ['open', 'flow'], 'wall mode': ['wall'], 'stop the wall': ['wall'], next: ['step'], 'put gamma on the wall': ['cast'], 'show my accounts on the TV': ['cast'], 'on the wall next screen': ['cast'], 'open the wall on the other screen': ['wall2'], 'show me my day': ['open', 'day'], 'show the agency': ['open', 'agency'], 'show me gamma and volatility': ['some'], 'compare order flow with rates': ['some'], 'pin the news': ['pin', 'news'], 'walk me through it': ['tour'], 'take me through the screens': ['tour'], 'unpin gamma': ['pin', 'gamma'], 'next screen': ['step'], 'go back': ['close'], 'close it': ['close'], 'show everything': ['all'], 'Show me everything': ['all'], 'hold this screen': ['hold'], 'stop listening': ['ears'],
  'how are my accounts': null, 'what is gamma': null, 'close my account': null, 'show me my tasks for tomorrow': null, 'what news is coming up': null, 'next payout': null, 'show me how close ATLAS is to payout': null, 'buy nq': null, 'walk me through the ATLAS rules': null, 'compare ATLAS and LIT': null, 'remove the milk from my list': null, 'keep going with the test': null, 'what is on the wall': null, 'open a trade': null };
for (const [q, w] of Object.entries(says)) { const c = S.command(q); ok(w ? c && c.do === w[0] && (!w[1] || c.id === w[1]) : !c, `"${q}" -> ${JSON.stringify(c)}`); }
ok(S.screenFor('How close is ATLAS to payout?') === 'accounts' && S.screenFor('is the vix high') === 'move' && S.screenFor('tell me a joke') === null, 'the screen that goes with an answer');
for (const s of S.SCREENS) ok(S.command('show me ' + s.words[0].replace(/\?|\(.*\)/g, '').trim()), s.id + ' opens by name');

/* what may go on a wall, and what a screen knows when the brain does not */
ok(S.forWall({ text: 'Nothing for the bots today.\nPlanner: Call the bakery.' }, D.my) === 'Nothing for the bots today.' && S.forWall({ text: 'Today: Call the bakery, then rest.' }, D.my) === null && S.forWall({ text: 'x', private: true }) === null && S.forWall({ text: 'ATLAS needs $921.' }, D.my) === 'ATLAS needs $921.', 'planner lines stay off the wall');
const rs = S.rescue('What did NQ do lately?', 'No NQ price yet: the PC has not reported.', D, NOW); ok(rs && rs.id === 'nq' && rs.text.startsWith(M.nq.line), 'the daily bars answer when the PC is silent'); ok(!S.rescue('How are my accounts?', '5 accounts: 1 funded', D, NOW), 'a real answer is left alone');

/* ears */
const { createEars } = await import(path.join(R, 'super-ears.js')); let T = 0, talking = false; const got = [], st = [], stops = [], recs = [];
class SR { constructor() { recs.push(this); } start() { this.on = true; } stop() { this.on = false; } abort() { this.on = false; } }
const E = createEars({ SR, now: () => T, setTimeout: (f) => { f._ = 1; E0.push(f); return E0.length; }, clearTimeout: () => {}, busy: () => talking, onask: (t) => got.push(t), onstop: () => stops.push(1), onstate: (s) => st.push(s) }); const E0 = [];
const hear = (t, f = true) => recs[recs.length - 1].onresult({ resultIndex: 0, results: [Object.assign([{ transcript: t }], { isFinal: f })] });
ok(!E.on(), 'off until he switches it on'); await E.start(); ok(E.on() && recs.length === 1, 'on');
hear('the bakery called about the invoice'); ok(!got.length, 'talk in the room without his name is thrown away'); hear('hey Jarvis, how are my accounts'); ok(got[0] === 'how are my accounts', 'his name, then the question');
hear('Jarvis'); T = 2000; hear('what is the news'); ok(got[1] === 'what is the news', 'his name alone, then the question'); hear('Jarvis'); T = 20000; hear('pass me the salt'); ok(got.length === 2, 'eight seconds later the room is private again');
talking = true; hear('Jarvis show me gamma'); ok(got.length === 2, 'his own voice does not wake him'); hear('jarvis stop'); ok(stops.length === 1, 'but "JARVIS, stop" does'); talking = false;
recs[0].onend(); E0.pop()(); ok(recs.length === 2, 'the browser stops listening by itself: it starts again'); recs[1].onerror({ error: 'not-allowed' }); ok(!E.on() && /blocked/.test(st[st.length - 1].line), 'a blocked microphone says so'); ok(st.every((s) => !/bakery|salt|invoice/.test(JSON.stringify(s))), 'nothing overheard reaches the page');

/* house rules */
for (const f of ['super-data.js', 'super-draw.js', 'super-ears.js', 'super-wall.js', 'super-wall.css', 'super.html']) { const t = fs.readFileSync(path.join(R, f), 'utf8'); ok(!/blitz|champagne|#(?:d4af37|c9a227|ffd700)|https?:\/\/(?!fonts\.)/i.test(t.replace(/http-equiv/g, '')), f + ': no outside host, no gold, no hidden bot'); }
console.log(`${n - bad}/${n} checks passed`); process.exit(bad ? 1 : 0);
