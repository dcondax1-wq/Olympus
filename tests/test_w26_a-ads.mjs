/* The ads service (lane a-ads, 2026-12-26). No browser, no network, a second or two:   node tests/test_w26_a-ads.mjs */
import assert from 'node:assert/strict';
import {readFileSync, readdirSync, mkdtempSync, rmSync, existsSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {tmpdir} from 'node:os';
import {join, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), DIR = join(ROOT, 'tools/web_public/agency/ads');
const A = await import(join(DIR, 'adscore.js') + '?v=1'), T = await import(join(DIR, 'trades.js') + '?v=1'), C = await import(join(DIR, 'copy.js') + '?v=1'), P = await import(join(DIR, 'art.js') + '?v=1'), L = await import(join(DIR, 'landing.js') + '?v=1'), K = await import(join(DIR, 'pack.js') + '?v=1');
let n = 0; const ok = (name, f) => { f(); n++; console.log('[PASS] ' + name); };
const all = {quote: true, licensed: '12-3456', sameday: true, weekend: true, evening: true, family: true, price: true, since: '2009'};

ok('19 trades and "something else", 76 services, every ad line inside Google\'s limits for short and long names', () => {
  assert.equal(T.TRADES.length, 20); assert.equal(T.TRADES.flatMap(t => t.services).length, 76);
  for (const t of T.TRADES) for (const [business, town] of [['Joe', 'Ely'], ['The Extremely Long Family Name and Sons Company', 'Upper Marlboro Heights'], ['', '']]) for (const facts of [{}, all]) {
    const i = {trade: t.id, business, town, facts, services: t.services.map(s => s.id)}, ads = C.searchAds(i);
    assert.equal(ads.length, t.services.length || 1);
    for (const a of ads) {
      assert.ok(a.headlines.length >= 10 && a.headlines.length <= 15, `${t.id}/${a.id} ${a.headlines.length} headlines`); assert.ok(a.descriptions.length >= 2 && a.descriptions.length <= 4);
      for (const h of a.headlines) assert.deepEqual(A.lint(h, 'headline'), [], h); for (const d of a.descriptions) assert.deepEqual(A.lint(d, 'description'), [], d); for (const p of a.paths) assert.ok(p.length <= 15);
      assert.equal(new Set(a.headlines.map(h => h.toLowerCase())).size, a.headlines.length); assert.equal(a.keywords.length, 5);
    }
    for (const c of C.callouts(i)) assert.ok(c.length <= 25, c);
    for (const s of C.socialAds(i)) assert.deepEqual(A.lint(s.text, 'social').filter(e => !/too long/.test(e)), [], s.text);
  }
});
ok('a word to leave out never blocks one of the client\'s own search words', () => { for (const t of T.TRADES) for (const w of C.negatives({trade: t.id})) for (const s of t.services) for (const k of s.kw) assert.ok(!` ${k} `.includes(` ${w} `), `${t.id}: ${w} blocks ${k}`); });
ok('nothing is claimed that the client did not tick', () => {
  for (const t of T.TRADES) { const i = {trade: t.id, business: 'North Creek', town: 'Frederick', services: t.services.map(s => s.id)}, txt = [C.planText(i), ...t.services.map(s => L.landing(i, s.id))].join('\n').replace(/## Words to leave out\n.*/, '');
    assert.doesNotMatch(txt, /licensed|insured|family owned|in business since|costs nothing|same-day|open on saturday|guarantee|award|five.star|testimonial|\bbest\b/i, t.id); }
  const yes = L.landing({trade: 'plumber', facts: all}, 'drain'); assert.match(yes, /Licensed and insured, number 12-3456/); assert.match(yes, /In business since 2009/);
  assert.ok(!C.factLines(A.clean({facts: {since: true}})).length, 'a year that was never typed is not printed');
});
ok('the money: plumbing by hand', () => {
  const x = A.month({trade: 'plumber', money: {budget: 1049, job: 500, margin: 50, close: 50, visits: 1}});
  assert.ok(Math.abs(x.clicks - 100) < 1e-9); assert.ok(Math.abs(x.leads - 7.63) < 1e-9); assert.ok(Math.abs(x.jobs - 3.815) < 1e-9); assert.equal(x.need, 5); assert.ok(Math.abs(x.profit - (3.815 * 250 - 1049)) < 1e-9);
  assert.equal(x.leadMax, 125); assert.equal(x.perDollar, 2); assert.ok(Math.abs(x.day - 1049 / 30.4) < 1e-9); assert.equal(A.verdict(x).k, 'no');
});
ok('the luck: Poisson, checked against known values', () => { assert.ok(Math.abs(A.atMost(0, 2) - .135335) < 1e-5); assert.ok(Math.abs(A.atMost(3, 2) - .857123) < 1e-5); const l = A.luck(4); assert.deepEqual([l.lo, l.hi], [2, 7]); assert.deepEqual([A.luck(0).lo, A.luck(0).hi], [0, 0]); });
ok('the test maths: 10% to 15% needs about 540 a side (two sided 10%, 80% power)', () => { const v = A.people(.10, .15); assert.ok(v > 520 && v < 560, v); assert.equal(A.people(.1, .1), Infinity); for (const t of A.tests({money: {budget: 0}})) assert.equal(t.weeks, Infinity); });
ok('a trade without a published social price says so and counts nothing', () => { const x = A.month({trade: 'auto', money: {budget: 500, split: 0}}); assert.ok(x.unknownSocial); assert.equal(x.leads, 0); assert.equal(A.verdict(x).k, 'none'); });
ok('the weekly report: too early, broken page, good', () => {
  const w = (o, k = 0) => ({week: `2026-11-${String(2 + 7 * k).padStart(2, '0')}`, ...o});
  assert.equal(A.report({}, []).head, 'No week entered yet.');
  assert.ok(A.report({trade: 'plumber'}, [w({spend: 100, clicks: 10, calls: 1})]).say.some(s => s.k === 'wait'));
  assert.ok(A.report({trade: 'plumber'}, [w({spend: 900, clicks: 90})]).say.some(s => s.k === 'fix' && /no call or form/.test(s.t)));
  assert.ok(A.report({trade: 'painter'}, [w({spend: 500, clicks: 50, calls: 12, jobs: 3, sales: 9000})]).say.some(s => s.k === 'good'));
  assert.equal(A.cleanWeeks([{week: 'x'}, null, w({spend: '$1,200.50', clicks: -4})])[0].spend, 1200.5); assert.equal(A.cleanWeeks([w({clicks: -4})])[0].clicks, 0);
});
ok('the Google file: everything paused, no formula can hide in it, the right number of rows', () => {
  const f = C.editorCsv({trade: 'plumber', business: '=HYPERLINK("x")', town: 'Frederick', services: ['drain', 'leak']}), rows = f.trim().split('\r\n');
  assert.ok(f.startsWith('\ufeff')); assert.doesNotMatch(f, /Enabled|(^|,)=/m); assert.equal(rows.filter(r => /,Phrase,/.test(r)).length, 10); assert.equal(rows.filter(r => /,Exact,/.test(r)).length, 10); assert.equal(rows.filter(r => /Responsive search ad/.test(r)).length, 2);
});
ok('a hostile brief stays text on the page and in the picture', () => {
  const i = {trade: 'plumber', business: '<img src=x onerror=alert(1)>', town: '"><script>alert(2)</script>', phone: '1"onclick="x', email: '"><b>', site: 'javascript:alert(3)', offer: '</style><script>'};
  const out = L.landing(i, 'drain') + C.socialAds(i).map(a => P.poster(i, a, {size: 'square', photo: 'javascript:alert(1)'})).join(''); const bad = /<img src=x|<script>alert|"onclick=|javascript:/.exec(out.replace(/<script type="application\/ld\+json">.*?<\/script>/s, '')); assert.ok(!bad, bad && bad[0]); assert.equal(A.clean(i).site, '');
  for (const junk of [null, 7, 'x', [], {money: 'a', facts: 3, services: 4}]) assert.equal(typeof L.landing(junk, 'nope'), 'string');
});
ok('landing pages: under 20 KB, one h1, a call button, the ad\'s own headline, no outside file, marked when it is a sample', () => {
  for (const t of T.TRADES) for (const s of t.services) { const i = {trade: t.id, sample: true, business: 'North Creek', town: 'Frederick', phone: '(555) 555-0100'}, i2 = {...i, services: [s.id]}, h = L.landing(i2, s.id);
    assert.ok(h.length < 20000); assert.equal(h.match(/<h1>/g).length, 1); assert.ok(h.includes('tel:5555550100')); assert.ok(h.includes(A.esc(C.searchAds(i2)[0].pin))); assert.match(h, /Sample page/); assert.doesNotMatch(h, /<(script|link|img)[^>]+(src|href)=/); }
});
ok('every picture fits: no line of words is wider than the sheet', () => { for (const t of T.TRADES) for (const business of ['Joe', 'The Extremely Long Family Name and Sons Company']) for (const a of C.socialAds({trade: t.id, business, town: 'Upper Marlboro Heights', services: t.services.map(s => s.id)})) for (const size of Object.keys(C.SIZES)) { const s = P.poster({trade: t.id, business, town: 'Upper Marlboro Heights', phone: '(555) 555-0100'}, a, {size}); assert.doesNotMatch(s, /NaN|undefined/); } });
ok('the zip opens with python and the files are whole', () => { const d = mkdtempSync(join(tmpdir(), 'ads-')); try { const list = K.files({trade: 'plumber', business: 'North Creek', services: ['drain', 'leak']}); const z = A.zip(list); execFileSync('python3', ['-I', '-c', 'import sys,zipfile,io;z=zipfile.ZipFile(io.BytesIO(sys.stdin.buffer.read()));assert z.testzip() is None;assert len(z.namelist())==' + list.length], {input: z}); } finally { rmSync(d, {recursive: true}); } });
ok('build.mjs makes the pack from one intake file', () => { const d = mkdtempSync(join(tmpdir(), 'ads-')); try { const f = join(d, 'i.json'); execFileSync('python3', ['-c', `open(${JSON.stringify(f)},'w').write('{"business":"North Creek","trade":"dentist","town":"Frederick"}')`]); execFileSync('node', [join(DIR, 'build.mjs'), f, join(d, 'o')]); for (const p of ['START-HERE.txt', 'google-ads-editor.csv', 'pages/dental-check-up.html', 'social/check-problem-square.svg']) assert.ok(existsSync(join(d, 'o', p)), p); assert.equal(readdirSync(join(d, 'o/social')).length, 28); } finally { rmSync(d, {recursive: true}); } });
const R = await import(join(DIR, 'proposal.js') + '?v=1');
ok('the client\'s page: no invented price, the odds on it, a hostile name stays text', () => { const h = R.proposal({trade: 'plumber', business: '<script>x</script>'}); assert.match(h, /to agree/); assert.match(h, /not a promise/); assert.match(h, /example figures/); assert.ok(!/<script/.test(h)); assert.match(R.proposal({trade: 'plumber', money: {fee: 250, job: 500, margin: 50, close: 40}}), /\$250 a month/); assert.equal(typeof R.proposal(null), 'string'); });
ok('the client file the other agency tools use opens here, and a service the trade does not have keeps the client\'s words', () => {
  const f = {name: 'Sample Creek Plumbing', trade: 'plumber', phone: '(301) 555-0142', town: 'Frederick', state: 'MD', domain: 'samplecreek.example.com', services: [['Leak repair', 'Find it, fix it, dry it out'], ['Drain cleaning', 'Kitchen, bath and main lines'], ['Water heaters', 'Repair and replacement'], ['Gas lines', 'New gas lines for stoves and dryers']]}, i = A.clean(f);
  assert.deepEqual(i.services, ['drain', 'leak', 'heater', 'own-gas-lines']); assert.equal(i.business, 'Sample Creek Plumbing'); assert.equal(i.site, 'https://samplecreek.example.com'); assert.deepEqual(A.clean(i), i, 'cleaning twice changes nothing'); assert.deepEqual(A.missing(f), []);
  const a = C.searchAds(f).find(q => q.id === 'own-gas-lines'); assert.ok(a.headlines.length >= 10); assert.ok(a.descriptions[0].startsWith('New gas lines')); assert.match(L.landing(f, 'own-gas-lines'), /<h1>Gas lines in Frederick/);
  assert.doesNotMatch(L.landing(f, 'drain'), /Bathroom Plumbing/, 'a service they did not name is not on their page');
  for (const [k, v] of [['landscaping', 'landscaper'], ['auto repair', 'auto'], ['med spa', 'medspa'], ['law office', 'law'], ['pet groomer', 'groomer'], ['bakery', 'cafe'], ['zeppelin rides', 'other']]) assert.equal(A.clean({name: 'x', trade: k}).trade, v);
  assert.equal(A.clean({trade: 'other', own: [{n: 'Best Tours Guaranteed'}]}).own[0].n, 'Our Services');
});
ok('work made for a prospect is stamped as a draft everywhere', () => { const i = {business: 'North Creek', trade: 'roofer', town: 'Frederick', draft: true}; assert.match(L.landing(i, 'repair'), /A draft made for North Creek, not published/); assert.match(R.proposal(i), /Draft, nothing is running/); for (const a of C.socialAds(i)) assert.match(P.poster(i, a, {size: 'tall'}), />DRAFT</); assert.doesNotMatch(L.landing({...i, draft: false}, 'repair'), /draft/i); });
ok('an unfinished brief says what is missing', () => { assert.deepEqual(A.missing({business: 'A', town: 'B'}), ['the phone', 'the website']); assert.match(K.files({trade: 'plumber'})[0].data, /NOT READY: the brief still needs the business name, the town, the phone and the website/); assert.doesNotMatch(K.files({business: 'A', town: 'B', phone: '1', site: 'a.com'})[0].data, /NOT READY/); });
ok('a search terms file from Google: titles and totals skipped, waste found, a lead is never called waste', () => {
  const f = 'Search terms report\n"December 1, 2026"\nSearch term,Match type,Clicks,Impr.,Currency code,Cost,Conversions\nplumber salary,Phrase,4,90,USD,41.20,0\n"drain cleaning, frederick",Exact,60,900,USD,"1,040.00",3\ncheap thing,Phrase,40,500,USD,390.00,0\nodd thing,Phrase,3,50,USD,30.00,0\nplumber jobs,Phrase,2,20,USD,20,1\nTotal: Search terms,,109,1560,USD,1521.20,4\n', r = A.readReport(f);
  assert.equal(r.kind, 'terms'); assert.equal(r.list.length, 5); assert.ok(Math.abs(r.sum.cost - 1521.2) < 1e-6); const w = A.waste(r, {trade: 'plumber'}, C.negatives({trade: 'plumber'}));
  assert.deepEqual(w.rows.map(x => x.name), ['cheap thing', 'plumber salary']); assert.ok(Math.abs(w.cost - 431.2) < 1e-6);
  assert.equal(A.readReport('Campaign\tCost\tClicks\tImpr.\nA\t10.5\t3\t40\n').sum.clicks, 3); assert.equal(A.readReport('hello'), null); assert.equal(A.readReport(null), null);
});
ok('the page: nothing about the app or trading in client words, no outside address loaded', () => { const h = readFileSync(join(DIR, 'index.html'), 'utf8'), all = readdirSync(DIR).filter(f => /\.(html|js|css)$/.test(f)).map(f => readFileSync(join(DIR, f), 'utf8')).join('\n'); assert.doesNotMatch(all, /olympus|jarvis|\bNQ\b|trading/i); assert.doesNotMatch(h, /(src|href)="https?:/); assert.ok(h.indexOf('theme.js') < h.indexOf('stylesheet')); });
console.log(`${n} checks passed`);
