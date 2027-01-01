// JARVIS BOOK (tools/web_public/jarvis/book.js, docs/JARVIS_BOOK_BRIEF.md lane A): the shape, the truth and the privacy of every line. Node, no browser.
//   node tests/test_jarvis_book.mjs [--dump [id regex]] [--area name]        (from the repo root)
// Truth, two ways: (1) every number in a `say` is a number in a file its area read, or a result of calc(); every calc() is done again here from its inputs, and the
// inputs must come from the files too; (2) the money lines are worked out again from the raw files, without the book's code.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

process.env.TZ = 'America/New_York';
const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), WEB = path.join(REPO, 'tools', 'web_public'), JV = path.join(WEB, 'jarvis'), arg = process.argv.slice(2);
let pass = 0, fail = 0;
const ok = (c, name, d) => { if (c) { pass++; console.log('PASS ' + name); } else { fail++; console.log('FAIL ' + name + (d === undefined ? '' : '  -> ' + (typeof d === 'string' ? d : JSON.stringify(d)).slice(0, 1500))); } };
const imp = (f) => import(pathToFileURL(path.join(JV, f)).href), read = (p) => { try { return fs.readFileSync(path.join(WEB, p), 'utf8'); } catch (_) { return null; } }, J = (p) => { const t = read(p); return t ? JSON.parse(t) : null; };
const { createReachPack } = await imp('reach.js'), { createBook, ACCT } = await imp('book.js'), { createNow, oddsOf } = await imp('now.js'), { RAPID25 } = await imp('reach-facts.js');
const BOARD = J('board/board.json'), NOW = BOARD.t * 1000 + 6 * 3600e3, D = (k) => new Date(NOW + k * 864e5).toISOString().slice(0, 10);
const store = (o) => ({ getItem: (k) => (k in o ? JSON.stringify(o[k]) : null), setItem() { throw new Error('the book wrote to the phone'); }, removeItem() { throw new Error('the book wrote to the phone'); } });
const mk = (get, storage, live) => { const N = createNow({ get, now: () => NOW, live: () => live || null, storage: storage || store({}) }); return createBook({ get, world: () => N.world(), oddsOf, RAPID25, storage: storage || store({}) }); };
const get = async (p) => J(p), B = mk(get), t0 = performance.now(), L = await B.lines(NOW), ms = performance.now() - t0, M = B.log(), by = new Map(L.map((l) => [l.id, l]));
const count = {}; L.forEach((l) => { count[l.area] = (count[l.area] || 0) + 1; });
if (arg.includes('--dump')) { const rx = new RegExp(arg[arg.indexOf('--dump') + 1] || '.'); L.filter((l) => rx.test(l.id)).forEach((l) => console.log(`${l.id}  [${[l.topic, ...(l.also || [])].join(' | ')}]${l.pol ? ' ' + l.pol : ''}\n    ${l.say}`)); }
console.log(`BOOK: ${L.length} lines, ${new Set(L.map((l) => l.topic)).size} topics, ${ms.toFixed(0)} ms, ${(JSON.stringify(L).length / 1024).toFixed(0)} KB · ${Object.entries(count).map(([k, v]) => `${k} ${v}`).join(', ')}`);

/* ---------------------------------------------------------------- the shape */
const PAGES = createReachPack({ getJSON: get, getText: async (p) => read(p), storage: store({}), live: () => null, now: () => NOW }).PAGES, pid = new Set((Array.isArray(PAGES) ? PAGES : Object.values(PAGES)).map((p) => p.id || p));
const KEYS = new Set(['id', 'topic', 'also', 'say', 'acct', 'day', 'week', 'month', 'pol', 'area', 'page', 'private']), POL = new Set(['pass', 'lose', 'up', 'down', 'min', 'max']);
const none = (name, f, show) => { const x = L.filter(f); ok(!x.length, name, x.slice(0, 5).map(show || ((l) => `${l.id}: ${l.say}`))); };
ok(!M.errors.length, 'BUILD: no area broke', M.errors); ok(by.size === L.length, 'SHAPE: every id once');
none('SHAPE: only the keys of the contract', (l) => Object.keys(l).some((k) => !KEYS.has(k)), (l) => [l.id, Object.keys(l)]);
none('SHAPE: topic, say, area and page on every line', (l) => !['id', 'topic', 'say', 'area', 'page'].every((k) => typeof l[k] === 'string' && l[k].length > 1));
none('PAGE: every page exists in reach.js', (l) => !pid.has(l.page), (l) => [l.id, l.page]);
none('SLOTS: acct, day, week, month and pol are valid', (l) => (l.acct && !ACCT[l.acct]) || (l.day && !/^\d{4}-\d\d-\d\d$/.test(l.day)) || (l.week && (!/^\d{4}-\d\d-\d\d$/.test(l.week) || new Date(l.week + 'T12:00:00Z').getUTCDay() !== 1)) || (l.month && !/^\d{4}-\d\d$/.test(l.month)) || (l.pol && !POL.has(l.pol)), (l) => l);
none('ALSO: 1 to 4 other wordings, none empty, none the topic', (l) => l.also && (!Array.isArray(l.also) || !l.also.length || l.also.length > 4 || l.also.some((a) => !a || a === l.topic)), (l) => l);
none('SAY: whole sentences, no junk', (l) => !/[.!?)]$/.test(l.say) || /undefined|NaN|\bnull\b|\[object|Infinity|\$-|--|\$\$| {2}|\.\.(?!\.)|[\u2013\u2014]/.test(l.say) || !/^[A-Z0-9"$+-]/.test(l.say));
none('SAY: 600 characters at the most', (l) => l.say.length > 600, (l) => [l.id, l.say.length]);
/* a topic may not carry a number that changes; names of accounts, plans, maturities and rules may */
const NAMES = /\b(25K|50K|#\d|\$\d[\d,]*|\d+[- ](year|month|day|hour|minute|point|session)s?|S&P 500|2 a\.m|1099|10-Q|24\/7|VIX\d\w|3D|\d+% )/gi;
none('TOPIC: no date and no changing number', (l) => [l.topic, ...(l.also || [])].some((t) => /\b(20\d\d-\d\d|(Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d)/.test(t) || /\d\.\d/.test(t.replace(NAMES, ''))), (l) => [l.id, l.topic]);
{ const seen = new Map(), dup = []; for (const l of L) { const k = [l.topic, l.acct, l.day, l.week, l.month, l.pol].join('|'); if (seen.has(k)) dup.push([seen.get(k), l.id]); else seen.set(k, l.id); } ok(!dup.length, 'TOPIC: two lines never share a topic and all their slots', dup.slice(0, 6)); }

/* ---------------------------------------------------------------- the subject is in the sentence */
const pretty = (d) => new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric' }).format(new Date(d + 'T12:00:00Z'));
none('SUBJECT: a line of an account names the account', (l) => l.acct && !l.say.includes(ACCT[l.acct]) && !(l.acct === 'atlas' && /ATLAS/.test(l.say)) && !(l.area === 'payouts' && /Builder (25|50)K/.test(l.say)));
none('SUBJECT: a line of a day names the day', (l) => l.day && !l.say.includes(pretty(l.day)));
none('SUBJECT: a line of a week names its Monday', (l) => l.week && !l.say.includes(pretty(l.week)));
none('SUBJECT: a line of a month names the month', (l) => l.month && !l.say.includes(new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', month: 'long' }).format(new Date(l.month + '-15T12:00:00Z'))));

/* ---------------------------------------------------------------- every number comes from the files */
const R = (v, d) => Number(Math.round(Math.abs(v) * 10 ** d + 1e-7) / 10 ** d), nums = (s) => (String(s).match(/\d[\d,]*(?:\.\d+)?/g) || []).map((x) => +x.replace(/,/g, '')).filter(Number.isFinite);
const setOf = (v, S) => { if (typeof v === 'number') { for (let d = 0; d < 5; d++) { S.add(R(v, d)); S.add(R(v * 100, Math.min(d, 2))); } } else if (typeof v === 'string') nums(v).forEach((x) => { for (let d = 0; d < 3; d++) S.add(R(x, d)); }); else if (v && typeof v === 'object') for (const k of Object.keys(v)) { if (/\d/.test(k)) setOf(k, S); setOf(v[k], S); } return S; };
const OP = { sum: (a) => a.reduce((x, y) => x + y, 0), sub: (a) => a[0] - a[1], mul: (a) => a.reduce((x, y) => x * y, 1), div: (a) => a[0] / a[1], min: (a) => Math.min(...a), max: (a) => Math.max(...a), mean: (a) => a.reduce((x, y) => x + y, 0) / a.length, abs: (a) => Math.abs(a[0]), count: (a) => a[0], days: (a) => Math.round((Date.parse(a[1] + 'T12:00:00Z') - Date.parse(a[0] + 'T12:00:00Z')) / 864e5) };
const wrong = M.log.filter((x) => !(Math.abs(OP[x.op](x.a) - x.v) < 1e-6)); ok(!wrong.length && M.log.length > 100, `MATHS: all ${M.log.length} calculations are right when done again`, wrong.slice(0, 5));
const FS = {}, ALL = new Set(); for (const [a, l] of Object.entries(M.files)) { const S = new Set(); l.forEach((p) => setOf(J(p), S)); FS[a] = S; S.forEach((x) => ALL.add(x)); } setOf(RAPID25, ALL);
const made = new Set(); M.log.forEach((x) => setOf(x.v, made)); const near = (S, v0) => { const v = Math.abs(v0); return [0, 1, 2, 3].some((d) => S.has(R(v, d)) && Math.abs(R(v, d) - v) < 1e-9); };
const orphan = M.log.filter((x) => !['count', 'days'].includes(x.op)).flatMap((x) => x.a.filter((v) => !near(ALL, v) && !made.has(R(v, 4)) && ![1, 100, 25000, 50000].includes(Math.abs(v))).map((v) => [x.op, v])); ok(!orphan.length, 'MATHS: every input is a number of a file or an earlier result', orphan.slice(0, 8));
/* names, dates and clock times are not amounts */
const bare = (s) => s.replace(/\b(Builder|Rapid EOD|Zlarior|ATLAS|Rapid|a|the) (25|50)K\b/g, ' ').replace(/\b(25|50)K\b/g, ' ').replace(/#\d+/g, ' ').replace(/\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}(, \d{4})?/g, ' ').replace(/\b(19|20)\d\d(-\d\d)?\b/g, ' ').replace(/\d{1,2}:\d\d( [AP]M)?/g, ' ').replace(/in 100\b/g, ' ');
const bad = []; let seenN = 0; for (const l of L.filter((x) => !x.private)) for (const v of nums(bare(l.say))) { seenN++; if (!near(FS[l.area], v) && !near(made, v) && !near(setOf(RAPID25, new Set()), v)) bad.push([l.id, v, l.say.slice(0, 160)]); }
ok(!bad.length, `NUMBERS: all ${seenN} numbers are in a file the area read, or worked out from one`, bad.slice(0, 8));

/* ---------------------------------------------------------------- the money lines, worked out again from the raw files */
const has = (id, ...w) => { const l = by.get(id); ok(l && w.every((x) => l.say.includes(x)), `FACT ${id}: ${w.join(' · ')}`, l ? l.say : 'no such line'); };
const usd = (v, s) => `${v < 0 ? '-' : s ? '+' : ''}$${Math.round(Math.abs(v)).toLocaleString('en-US')}`, c2 = (v, s) => { const a = Math.round(Math.abs(v) * 100) / 100; return `${v < 0 ? '-' : s ? '+' : ''}$${a % 1 ? a.toLocaleString('en-US', { minimumFractionDigits: 2 }) : a.toLocaleString('en-US')}`; };
const add = (l) => l.reduce((a, b) => a + b, 0), A = BOARD.accounts.filter((a) => ACCT[a.key]), EV = A.filter((a) => a.stage === 'eval'), RU = J('ledger/rules.json'), startOf = (a) => (/50K/.test(a.plan) ? 50000 : 25000);
for (const a of A) { const f = a.stage === 'funded', up = a.balance - startOf(a);
  has(`acct.${a.key}.balance`, f ? usd(up, true) : usd(a.balance)); has(`acct.${a.key}.since`, up < 0 ? 'down' : 'up', usd(Math.abs(up))); has(`acct.${a.key}.room`, usd(a.room)); has(`acct.${a.key}.floor`, usd(a.floor)); if (!f) has(`acct.${a.key}.to_pass`, usd(a.to_pass)); }
has('accts.evalsgo', usd(add(EV.map((a) => a.to_pass)))); has('accts.roomsum', usd(add(A.map((a) => a.room))));
{ const l = A.slice().sort((x, y) => x.room - y.room), g = EV.slice().sort((x, y) => x.to_pass - y.to_pass); ok(by.get('accts.leastroom').acct === l[0].key && by.get('accts.closest').acct === g[0].key && by.get('accts.farthest').acct === g[g.length - 1].key, 'FACT which account: least room, closest and farthest'); }
for (const p of ['builder_25k', 'builder_50k']) { const y = RU.plans[p].payout, t = J('business/plan.json').tax; has(`pay.${p}.firstat`, usd(y.buffer + y.min)); has(`pay.${p}.minnet`, usd(y.min * y.split), usd(y.min * y.split * (1 - t))); has(`pay.${p}.maxnet`, usd(y.max * y.split), usd(y.max * y.split * (1 - t))); has(`pay.${p}.count`, `${y.max_payouts} payouts`); }
{ const a = A.find((x) => x.stage === 'funded'), y = RU.plans.builder_25k.payout, up = a.balance - 25000; has('pay.atlas.togo', usd(y.buffer + y.min - up)); has('pay.atlas.tofull', usd(y.buffer + y.max - up)); }
{ const WR = J('nq/week_review.json'), TL = J('trading/trades.json').trades.filter((t) => t.src === 'live'); for (const w of WR.weeks) { has(`week.${w.key}.usd`, c2(Math.abs(w.totals.usd)), `${w.totals.n} live trade`); for (const d of w.days) if (d.traded) has(`day.${d.d}.usd`, c2(Math.abs(d.usd))); }
  // one total for a month: every trade of the log, and every live trade only the Week page has (Dec 1 2026: one without a bot name)
  const KEY = { z50k: 1, z25k2: 2, rapid: 3, rapid25: 3, atlas25: 4, atlas25f: 4, rapid2: 5 }, WK = WR.weeks.flatMap((w) => w.accounts.flatMap((a) => a.trades.filter((t) => t.mode === 'live' && !TL.some((z) => z.day === t.day && KEY[z.ak] === KEY[a.id] && z.bot === t.bot && z.hm === t.in_hm)))), ALLT = TL.concat(WK);
  for (const m of new Set(ALLT.map((t) => t.day.slice(0, 7)))) { const l = ALLT.filter((t) => t.day.startsWith(m)), d = {}; l.forEach((t) => { d[t.day] = (d[t.day] || 0) + t.usd; }); const v = Object.values(d); has(`month.${m}.usd`, c2(Math.abs(add(l.map((t) => t.usd)))), `${l.length} trade`); has(`month.${m}.days`, `${v.filter((x) => x > 0.005).length} green day`, `${v.filter((x) => x < -0.005).length} red day`); }
  { const days = WR.weeks.flatMap((w) => w.days).filter((x) => x.d.startsWith('2026-12') && x.traded), t = add(days.map((x) => x.usd)); const from = WR.weeks.map((w) => w.key).sort()[0], same = ALLT.filter((x) => x.day.startsWith('2026-12') && x.day >= from);          // the Week page keeps four weeks: from its first day on, every trade must be in both
    if (days.length) ok(same.length && Math.abs(add(same.map((x) => x.usd)) - t) < 0.02, `FACT December: from ${from} on, the trades of the month are the same as the days on the Week page added up (${t.toFixed(2)})`); }
  { const G = RU.mffu; has('rule.hedge', 'banned'); has('rule.copy', 'allowed'); has('rule.overnight', '4:10 PM'); has('rule.dormant', 'dormant'); has('rule.livebreach', `${G.live_cooldown_days} days`); has('rule.activation', '$0'); has('cost.micro', c2(RU.limits.builder_25k.comm_rt_micro)); has('price.b50.list', c2(RU.plans.builder_50k.price_list), c2(RU.plans.builder_50k.price_owner)); has('pay.builder_25k.wait', `${G.builder.wait_hours} hours`); has('pay.rapid25.wait', `${G.rapid_25k.wait_hours} hours`); has('acct.zlarior.lock', '$50,100'); has('acct.atlas.lock', '+$100'); has('pay.builder_25k.days', 'at least 2 traded days'); }
}
{ const O = J('business/atlas_only.json').rows; for (const [n, k] of [['ATLAS funded', 'atlas'], ['Zlarior B50', 'zlarior'], ['Rapid EOD 25K', 'rapid1'], ['Rapid EOD 25K #2', 'rapid2'], ['Zlarior 25K #2', 'fresh25']]) has(`six.${k}.lost`, `${Math.round(O.H2.accounts[n].lost_6m)} in 100`, `${Math.round(O.REF.accounts[n].lost_6m)} in 100`); }

/* the other areas, from the raw files */
const areaMin = { accounts: 80, payouts: 30, odds: 30, days: 150, vol: 20, terrain: 15, gamma: 8, markets: 15, liquidity: 12, orderflow: 10, dayplan: 20, news: 40, earnings: 40, rates: 15, scout: 30, kalshi: 20, strategy: 60, plan: 40, pc: 5, agency: 80, research: 100 };
{ const low = Object.entries(areaMin).filter(([k, v]) => (count[k] || 0) < v); ok(!low.length && L.length >= 700, `COUNT: 700 lines or more (${L.length}) and no area went empty`, low.map(([k, v]) => `${k} ${count[k] || 0} < ${v}`)); }
{ const O = J('agency/offers/offers.json'); for (const p of O.packages) { has(`ag.${p.id}.price`, p.name, usd(p.price), usd(p.monthly)); has(`ag.${p.id}.deposit`, usd(p.price * O.deposit)); has(`ag.${p.id}.year`, usd(p.price + 12 * p.monthly)); has(`ag.${p.id}.days`, `${p.days} days`); }
  const b = O.packages.map((p) => [p.name, p.price + 12 * p.monthly]).sort((x, y) => y[1] - x[1])[0]; has('ag.best', b[0], usd(b[1])); for (const x of O.extras) has(`ag.x.${x.id}`, usd(x.price)); }
{ const m = J('business/dash.json').backtest.months.filter((x) => x[0] >= '2026-01'); for (const x of m) has(`lit.month.${x[0]}`, 'Backtest, not real money', usd(x[1], true)); }
{ const f = J('research/foundry/leaderboard.json'), po = f.misses.find((x) => /Power of Three/.test(x.name)); has('fnd.power-of-three-amd', `failed ${Object.values(po.rules).filter((r) => r && r.ok === false).length} of`); has('fnd.count', String(f.tested), f.n_variants_total.toLocaleString('en-US')); }
{ const k = J('kalshi/k8.json'), c = J('kalshi/cloud_paper.json').live_legs; has('kal.paper', 'on paper', `${c.won} won`, c2(c.net_usd, true)); has('kal.pool', `${k.pool.won} of ${k.pool.n}`); }
{ const d = J('business/decisions.json').items.filter((i) => i.status === 'open'); has('dec.open', `${d.length} decision`); }
{ const s = J('renaissance/trading_state.json').pause; has('plan.pause', 'Trading is off', pretty(s.from), pretty(s.until)); }
none('HARD LINE: a backtest line says it is one', (l) => /^lit\.(month|.*\.net)/.test(l.id) && !/Backtest, not real money/.test(l.say));
none('HARD LINE: JARVIS never tells the owner to arm, change a size or take a trade', (l) => /\b(you should|go ahead and|now) (arm|trade|buy|sell|go live)|\barm (the|your) (bot|account)/i.test(l.say));

/* ---------------------------------------------------------------- the phone's own data */
{ const T0 = NOW - 5 * 3600e3, dd = (k) => new Date(T0 + k * 864e5).toISOString().slice(0, 10);
  const P = { 'ren.personal.v1': { shifts: [{ id: 's1', kind: 'shift', date: dd(2), start: '17:00', end: '23:00', place: 'Testplace' }], bills: [{ id: 'b1', name: 'Phonebill', amount: 41.5, due: dd(3) }], dates: [{ id: 'd1', name: 'Testday', date: dd(5) }], notes: [{ id: 'n1', text: 'Testnote about paint' }], spots: [{ id: 'k1', what: 'Spare key', where: 'blue drawer' }] }, 'ren.planner.tasks': [{ id: 't1', text: 'Testtask', done: false, due: dd(1) }], 'ren.personal.google.events': { events: [{ t: 'Testmeeting', s: dd(4) + 'T15:00:00Z', e: dd(4) + 'T16:00:00Z' }] } };
  const l = await mk(get, store(P)).lines(NOW), me = l.filter((x) => x.private), pub = l.filter((x) => !x.private), txt = (x) => JSON.stringify(x), W = /Testplace|Phonebill|Testday|Testnote|Spare key|spare key|blue drawer|Testtask|Testmeeting/;
  ok(me.length >= 15 && ['Testplace', 'Phonebill', 'Testday', 'Testnote', 'blue drawer', 'Testtask', 'Testmeeting'].every((w) => me.some((x) => x.say.includes(w))), `PRIVATE: ${me.length} lines from the phone, one for each kind`, me.map((x) => x.say));
  ok(me.some((x) => x.id === 'me.shift' && x.say.includes('5:00 PM') && x.say.includes(pretty(dd(2)))) && me.some((x) => /Phonebill/.test(x.say) && /\$41\.50/.test(x.say)), 'PRIVATE: the next shift and the bill are right');
  ok(!pub.some((x) => W.test(txt(x))), 'PRIVATE: nothing of the phone in a line without the mark'); ok(!me.some((x) => /undefined|NaN|\bnull\b/.test(x.say)) && me.every((x) => pid.has(x.page)), 'PRIVATE: whole lines with a page', me.filter((x) => !pid.has(x.page)).map((x) => [x.id, x.page]));
  ok(!L.some((x) => x.private), 'PRIVATE: an empty phone gives no private line');
  const lk = await mk(get, store({ 'ren.personal.lock': { v: 1, ct: 'x' } })).lines(NOW); ok(!lk.some((x) => x.private), 'PRIVATE: a locked phone gives no private line');
  const br = await mk(get, { getItem: () => '{broken' }).lines(NOW); ok(br.length === L.length, 'PRIVATE: broken phone data breaks nothing'); }
{ const z = A.find((a) => a.key === 'zlarior'), lv = { has: true, pc: { state: 'flat', label: 'Flat', age: 120, heardT: NOW / 1000 - 120 }, cards: { lit: {}, atlas: {} }, ops: { armed: { paused: 'Tue Jan 5' } }, accounts: [{ id: 'lit', balance: z.balance + 111, room: z.room + 111, toGo: z.to_pass - 111 }] };
  const b = mk(get, null, lv), l = await b.lines(NOW), x = l.find((q) => q.id === 'acct.zlarior.balance'); ok(!b.log().errors.length && l.length > 1000 && x && x.say.includes(usd(z.balance + 111)) && /live from the PC/.test(x.say) && !l.some((q) => /undefined|NaN/.test(q.say)), 'LIVE: with the PC on the live balance is told', [b.log().errors, x]); console.log('     live line: ' + (x || {}).say); }
{ const later = Math.max(NOW + 12 * 864e5, Date.parse(JSON.parse(fs.readFileSync(path.join(WEB, 'business/goals.json'), 'utf8')).hold.until + 'T17:00:00Z')), t = await mk(get).lines(later); ok(t.length > 700 && !t.some((x) => /undefined|NaN/.test(x.say)) && !t.some((x) => /^Trading is off/.test(x.say)), `LATER: after the pause, ${t.length} lines and no old pause`, t.filter((x) => /^Trading is off/.test(x.say)).map((x) => x.say)); }

/* ---------------------------------------------------------------- privacy, hard lines, a broken phone */
const PUB = L.filter((l) => !l.private).map((l) => `${l.topic} ${l.say}`).join('\n');
ok(!new RegExp('bl' + 'itz', 'i').test(PUB), 'HARD LINE: never the hidden bot'); ok(!/START_BOT|GO_LIVE|your phrase|the live phrase/i.test(PUB), 'HARD LINE: no start file, no phrase');
ok(!/\b[\w.+-]+@[\w-]+\.\w+|\(\d{3}\) ?\d{3}-\d{4}|\b\d{3}-\d{3}-\d{4}\b|MFFU(EV|SF)\w*\d{4}|gsk_|\bsk-\w/i.test(PUB), 'PRIVACY: no mail address, phone number, account id or key');
{ const E = mk(async () => null), l = await E.lines(NOW); ok(!l.some((x) => !x.private), 'NO FILES: no line, no crash', l.slice(0, 2)); }
{ const o = async (p) => (/board|goals|week_review|trades/.test(p) ? null : J(p)), l = await mk(o).lines(NOW); ok(l.length > 20 && !l.some((x) => /undefined|NaN|\$-/.test(x.say)), `HALF THE FILES: ${l.length} lines, none broken`); }
{ const l = await mk(async (p) => { const t = J(p); return t && !Array.isArray(t) ? Object.fromEntries(Object.keys(t).map((k) => [k, null])) : t; }).lines(NOW); ok(!l.some((x) => /undefined|NaN|\bnull\b/.test(x.say)), 'EMPTY FILES: nothing made up', l.slice(0, 2)); }
const code = read('jarvis/book.js'); ok(!/\(\?<[=!]/.test(code), 'CODE: no regex lookbehind (iPhone Safari 16)'); ok(!/\b(document|XMLHttpRequest|innerHTML|setItem)\b|fetch\(/.test(code), 'CODE: no page, no request, no write'); ok(!/https?:\/\//.test(code), 'CODE: no outside host');
console.log(`\n${pass}/${pass + fail} passed`); process.exit(fail ? 1 : 0);
