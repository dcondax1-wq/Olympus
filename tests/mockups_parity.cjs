// The chart mock-ups' JS core against Python (tests/test_mockups.py writes the input file): node tests/mockups_parity.cjs <par.json> [part] [parts]
// Every recorded session is replayed bar by bar: at each bar's close, and one second into the next bar with only its open known, the core must
// draw exactly the steps the Python file holds up to that moment. Prints one JSON array of [name, ok, info].
const fs = require('fs'), path = require('path'), web = path.resolve(__dirname, '..', 'tools', 'web_public');
const P = require(path.join(web, 'nq', 'planner_core.js')), d = JSON.parse(fs.readFileSync(process.argv[2])), part = +(process.argv[3] || 0), parts = +(process.argv[4] || 1);
const key = (o) => JSON.stringify(o, (q, v) => (v && typeof v === 'object' && !Array.isArray(v) ? Object.fromEntries(Object.entries(v).sort()) : v));
const cut = (M, T) => M.map((m) => ({ ...m, steps: m.steps.filter((z) => z.t <= T) })).filter((m) => m.steps.length);
const R = [], days = Object.keys(d.days).sort().filter((_, i) => i % parts === part);
const diff = (A, B) => { A = A.map(key); B = B.map(key); let q = 0; while (q < A.length && A[q] === B[q]) q++; return q < Math.max(A.length, B.length) ? { py: (A[q] || '').slice(-400), js: (B[q] || '').slice(-400) } : null; };
let n = 0, f = 0, bad = null, badF = null, badLv = null;
for (const k of days) {
  const x = d.days[k], whole = P.session(x.ctx, x.bars, d.typ, { ones: x.ones });
  if (key(whole.levels) !== key(x.py.levels)) badLv = badLv || k;
  for (let i = 0; i < x.bars.length; i++) {
    const b = x.bars[i], open = [b[0], b[1], b[1], b[1], b[1]], before = x.bars.slice(0, i);
    let e = diff(cut(x.py.mock, b[0] + 1), P.session(x.ctx, before.concat([open]), d.typ, { now: b[0] + 1, ones: x.ones.filter((o) => o[0] < b[0]) }).mock); f++;
    if (e && !badF) badF = { day: k, bar: b[0], ...e };
    e = diff(cut(x.py.mock, b[0] + 300), P.session(x.ctx, before.concat([b]), d.typ, { now: b[0] + 300, ones: x.ones.filter((o) => o[0] < b[0] + 300) }).mock); n++;
    if (e && !bad) bad = { day: k, bar: b[0], ...e };
  }
}
R.push([`JS = Python at every bar's close, ${days.length} sessions, ${n} cuts`, n > 0 && !bad, bad]);
R.push([`JS = Python one second into every bar, ${f} cuts`, f > 0 && !badF, badF]);
R.push([`the levels are the same on ${days.length} sessions`, !badLv, badLv]);
if (part === 0) {                                                      // the page's side, on the published files
  const doc = JSON.parse(fs.readFileSync(path.join(web, 'nq', 'mockups.json'))), st = JSON.parse(fs.readFileSync(path.join(web, 'renaissance', 'trading_state.json'))), now = 1798300000;
  const p = P.open(doc, st), mk = (on) => P.open(doc, { pause: on ? { from: '2030-01-01', until: '2030-02-01' } : null }), jan = Date.UTC(2030, 0, 10) / 1000;
  R.push(['the badge follows the published pause: on, over, none', mk(true).badge(jan) === 'Mock-up. Trading is off.' && mk(true).badge(jan + 40 * 86400) === 'Mock-up. Not an order.' && mk(false).badge(jan) === 'Mock-up. Not an order.']);
  const all = []; let holes = null, future = null;
  for (const day of p.days) for (const m of doc.days[day].mock) for (const z of m.steps) {
    const q = p.day(day, z.t).find((v) => v.id === m.id); all.push(q);
    if (!q || !q.when || /[{}]|undefined|NaN|null/.test(q.when)) holes = holes || [day, m.id, z];
    if (q && q.steps.some((v) => v.t > z.t)) future = future || [day, m.id];
  }
  all.push(...p.next().mock);
  R.push([`every state has a whole sentence (${all.length})`, !holes, holes]);
  R.push(['played back to T, nothing later shows', !future, future]);
  const bot = all.map((q) => q.when).join('\n') + JSON.stringify(doc.say) + JSON.stringify(doc.next.notes);
  R.push(['no advice, no other bot, no jargon', !/\byou should|\bwe recommend|\bbuy now|\bsell now|BLITZ|CISD|divergence|inducement/i.test(bot), (bot.match(/.{30}(you should|BLITZ|CISD|divergence|inducement).{20}/i) || [])[0]]);
  R.push(['a plan with a price shows $ first', all.filter((q) => q.state === 'on' || q.state === 'waiting').every((q) => /^(About )?\$|^No trade/.test(q.when) || q.code === 'be'), (all.find((q) => (q.state === 'on' || q.state === 'waiting') && !/^(About )?\$|^No trade/.test(q.when) && q.code !== 'be') || {}).when]);
  const plain = all.filter((q) => q.odds);
  R.push(['both roads: every live plan has its odds and $ at the size, a refused one has neither', plain.length > 50 && all.every((q) => (q.state === 'cancelled' || q.code === 'deep' || q.code === 'nogoal') ? !q.odds && !q.size : q.odds && q.odds.ok && q.odds.won === q.hist.won && q.odds.n === q.hist.n && q.odds.per1 === q.hist.avgR && (!q.size || (q.size.q >= 1 && q.size.risk >= 0 && q.size.win > 0)))]);
  const few = JSON.parse(JSON.stringify(doc)); Object.values(few.hist).forEach((h) => { h.n = 29; });
  R.push(['under 30 past cases: "Too few to say.", no odds', P.open(few, st).next().mock.every((m) => m.odds.ok === false && m.odds.won === null && m.odds.per1 === null && m.odds.text === 'Too few to say.')]);
  const sz = d.sizes.find((v) => { const e = 20000, m = { id: 'x', kind: 'sr', side: 'long', name: 'x', px: e, steps: [{ t: 1, s: 'on', c: 'on', e, st: e - v[0], tg: e + v[1] }] }; const q = P.at(m, 1, doc, doc.hist).size; return (q ? q.q : 0) !== v[2]; });
  R.push([`the size is the engine's own (${d.sizes.length} cases)`, d.sizes.length > 100 && !sz, sz]);
  const nx = p.next(), day0 = Object.keys(d.days).sort().pop(), x = d.days[day0], sh = nx.opens - x.bars[0][0];
  R.push(['2-3 scenarios for the next session, each with its record', nx.mock.length >= 2 && nx.mock.length <= 3 && nx.mock.every((m) => m.hist.n > 0 && m.hist.note), nx.mock.length]);
  R.push(['live before the open = the scenarios; a session later = nothing old', p.live([], { now }).mock.length === nx.mock.length && p.live([], { now: nx.opens + 90000 }).late === true && p.live([], { now: nx.opens + 90000 }).mock.length === 0]);
  const bars = x.bars.slice(0, 40).map((b) => [b[0] + sh, ...b.slice(1)]);
  R.push(['live takes the running session', p.live(bars, { now: bars[39][0] + 100 }).ok === true]);
  R.push(['Zlarior is only "Zlarior (paused)", off by default', P.LIT.label === 'Zlarior (paused)' && P.LIT.on === false]);
}
console.log(JSON.stringify(R));
process.exit(R.every((r) => r[1]) ? 0 : 1);
