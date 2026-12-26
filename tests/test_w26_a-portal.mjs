// The client side (lane a-portal, 2026-12-26): the intake file, the project dates, the report, renewals, the private link. No browser, no network.
//   node tests/test_w26_a-portal.mjs
import fs from 'node:fs';
import assert from 'node:assert/strict';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as C from '../tools/web_public/agency/intake/intakecore.js';
import * as K from '../tools/web_public/agency/portal/clientcore.js';
import { SAMPLE_INTAKE, sample } from '../tools/web_public/agency/portal/sample.js';
const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), rd = (p) => fs.readFileSync(path.join(ROOT, p), 'utf8');
const FIX = JSON.parse(rd('tests/fixtures/w26_made_up_client.json')), book = JSON.parse(rd('tools/web_public/agency/portal/book.json')), pb = JSON.parse(rd('agency/pricebook.json'));
let n = 0; const t = async (name, fn) => { await fn(); n++; console.log('[PASS] ' + name); };

await t('the intake file: the agreed client goes in and out unchanged, same keys, same order', () => {
  const it = C.toIntake(FIX); assert.deepEqual(it, FIX); assert.deepEqual(Object.keys(it), Object.keys(FIX)); assert.deepEqual(C.check(it), []);
  assert.deepEqual(Object.keys(C.toIntake({})).filter((k) => !C.KEYS.includes(k)), []); for (const k of C.KEYS) assert.ok(k in C.toIntake({}), k);
  const { _note, ...rest } = FIX; assert.deepEqual(SAMPLE_INTAKE, rest);
});
await t('it comes back out of a pasted email: plain, quoted with >, line-wrapped, curly quotes', () => {
  const it = C.toIntake(FIX), mail = C.toText(it);
  assert.deepEqual(C.fromText(C.toFile(it)), it); assert.deepEqual(C.fromText('Hi!\n' + mail + '\nSent from my phone'), it);
  assert.deepEqual(C.fromText(mail.split('\n').map((x) => '> ' + x).join('\n')), it);
  const it2 = { ...it }; delete it2._note; assert.deepEqual(C.fromText(C.toText(it2).replace(/ ([A-Z])/g, '\n$1')), it2);
  assert.equal(C.fromText('no client here {"a":1}'), null); assert.equal(C.fromText('{"name": "cut off", "phone": "3'), null);
});
await t('hours: every form goes both ways; junk is refused', () => {
  for (const h of ['Mo-Fr 07:00-17:00; Sa 08:00-12:00; Su off', '24/7', 'Mo 09:00-17:00; Tu off; We-Su 10:00-18:00']) assert.equal(h === '24/7' ? C.hoursString([], true) : C.hoursString(C.parseHours(h)), h);
  assert.equal(C.hoursNice('Mo-Fr 07:00-17:00; Sa-Su off'), 'Mon to Fri 7 am to 5 pm, Sat and Sun closed'); assert.equal(C.parseHours('whenever'), null); assert.equal(C.hoursString(C.DAYS.map(() => ({ closed: true }))), '');
});
await t('checks: missing things, bad phone, bad domain, claims that need proof', () => {
  const f = (o) => C.check(C.toIntake({ ...FIX, ...o })).map((x) => x.field);
  assert.deepEqual(f({ name: '' }), ['name']); assert.deepEqual(f({ phone: '555' }), ['phone']); assert.deepEqual(f({ domain: 'x.github.io' }), ['domain']); assert.deepEqual(f({ domain: '', need_domain: true }), []); assert.equal(C.webLink('@joes.barber', 'instagram'), 'https://www.instagram.com/joes.barber'); assert.equal(C.webLink('maps.app.goo.gl/abc'), 'https://maps.app.goo.gl/abc'); assert.equal(C.webLink('javascript:alert(1)'), '');
  assert.deepEqual(f({ tagline: 'Licensed and insured' }), ['tagline']); assert.deepEqual(f({ about: 'An award for our work' }), ['about']); assert.deepEqual(f({ about: 'Family run since 1998' }), []); assert.deepEqual(f({ about: 'Our prices are generated fairly' }), []);
  assert.equal(C.cleanDomain('https://www.JoesDiner.com/menu?x=1'), 'joesdiner.com'); assert.equal(C.cleanPhone('1 301-555-0142'), '(301) 555-0142');
  const np = C.toIntake({ ...FIX, pay: 'no_upfront' }); assert.equal(np.pay, 'none'); assert.equal(K.newProject(np, book, '2027-01-04').pay, 'no_upfront');
  assert.equal(C.toIntake({ ...FIX, code: '<b>FR-1' }).code, 'bFR-1');
});
await t('prices on the client pages are the price book', () => {
  for (const p of pb.packages) { const q = book.packages.find((x) => x.id === p.id); assert.equal(q.setup, p.setup); assert.equal(q.monthly, p.monthly); }
  assert.equal(book.no_upfront.monthly, pb.no_upfront.monthly); assert.deepEqual(book.care_plan, pb.care_plan);
  for (const f of ['portal/client.js', 'portal/desk.js', 'portal/clientcore.js', 'intake/intake.js']) assert.ok(!/\$\d/.test(rd('tools/web_public/agency/' + f)), f + ' has a typed-in price');
});
await t('project dates: 7 days from the deposit; a late client moves the launch, our own lateness is said out loud', () => {
  const p = K.newProject(FIX, book, '2027-01-04', 'c1'); assert.equal(K.tracker(p, book, '2027-01-04').now.id, 'deposit'); assert.equal(K.tracker(p, book, '2027-01-04').liveDue, '');
  K.setStep(p, 'deposit', true, '2027-01-05'); let x = K.tracker(p, book, '2027-01-05'); assert.equal(x.liveDue, '2027-01-12'); assert.equal(x.shift, 0);
  x = K.tracker(p, book, '2027-01-09'); assert.equal(x.shift, 3); assert.equal(x.liveDue, '2027-01-15'); assert.equal(x.waiting, 'you'); assert.match(x.shiftLine, /3 days/);
  K.setStep(p, 'photos', true, '2027-01-06'); x = K.tracker(p, book, '2027-01-20'); assert.equal(x.waiting, 'us'); assert.equal(x.now.id, 'draft'); assert.deepEqual(x.by, { you: 0, us: 12 }); assert.equal(x.liveDue, '2027-01-24'); assert.match(x.shiftLine, /We are 12 days late, that is on us/);
  K.setStep(p, 'draft', true, '2027-01-08'); K.setStep(p, 'words', true, '2027-01-09'); x = K.tracker(p, book, '2027-01-12'); assert.deepEqual(x.by, { you: 2, us: 0 });
  assert.equal(p.files.find((f) => f.id === 'logo').state, 'in'); K.setStep(p, 'live', true, '2027-01-12'); assert.equal(K.tracker(p, book, '2027-01-13').build, 5);
  for (const pkg of ['starter', 'callengine', 'signature3d']) { const y = K.newProject({ ...FIX, package: pkg }, book, '2027-01-04'); assert.equal(new Set(K.stepsOf(y, book).map((s) => s.id)).size, K.stepsOf(y, book).length); }
});
await t('report: only entered numbers; an empty field is never a zero; no false comparison', () => {
  const p = K.newProject(FIX, book, '2027-01-04', 'c1'); assert.ok(K.report(p, book).empty);
  K.setMonth(p, '2027-01', { calls: '12', forms: '', rating: '4.84' }); let r = K.report(p, book); assert.equal(r.contacts, 12); assert.equal(r.rows.find((x) => x.id === 'forms').v, null); assert.match(r.head, /12 calls in January/); assert.match(r.line, /no earlier month/); assert.equal(r.rating, 4.8);
  K.setMonth(p, '2027-02', { calls: '15', forms: '6' }); r = K.report(p, book); assert.equal(r.contacts, 21); assert.match(r.line, /counted another way/); assert.equal(r.rows[0].d, 3); assert.equal(r.series.forms.filter((x) => x.v !== null).length, 1);
  K.setMonth(p, '2027-03', { calls: '0', forms: '0' }); r = K.report(p, book); assert.match(r.head, /No calls or messages in March/); assert.equal(r.cost, null); assert.match(r.line, /21 fewer/);
  K.setMonth(p, '2027-03', { calls: '-4', forms: 'abc', rating: '9' }); assert.ok(!p.months['2027-03']); assert.equal(K.report(p, book, '2027-02').cost.per, 3.76);
  assert.equal(K.pasteMonths(p, 'month\tcalls\tmessages\n2027-04\t1,204\t3\nbad\t1\t1'), 1); assert.equal(p.months['2027-04'].calls, 1204);
});
await t('renewals: term, notice, 3 months, switch to the care plan, month ends', () => {
  assert.equal(K.addMonths('2027-01-31', 1), '2027-02-28'); assert.equal(K.addMonths('2028-02-29', 12), '2029-02-28'); assert.equal(K.prevMonth('2027-01'), '2026-12');
  const p = K.newProject(FIX, book, '2027-01-04', 'c1'); assert.deepEqual(K.renewals(p, book, '2027-01-04'), []); K.setStep(p, 'deposit', true, '2027-01-05'); K.setStep(p, 'live', true, '2027-01-12');
  const r = K.renewals(p, book, '2027-02-01'), g = (id) => r.find((x) => x.id === id).date; assert.equal(g('term'), '2028-01-12'); assert.equal(g('notice'), '2027-12-13'); assert.equal(g('fresh'), '2027-04-12');
  p.pay = 'no_upfront'; assert.equal(K.renewals(p, book, '2027-02-01').find((x) => x.id === 'switch').date, '2028-01-05'); p.pay = 'standard'; p.pkg = 'callengine'; assert.equal(K.renewals(p, book, '2027-02-01').find((x) => x.id === 'min').date, '2027-04-12');
  const c = K.ics(p, book, '2027-02-01'); assert.match(c, /BEGIN:VCALENDAR\r\n/); assert.equal(c.match(/BEGIN:VEVENT/g).length, c.match(/END:VEVENT/g).length);
});
await t('the private link: goes both ways, short enough for a text, leaves the private parts out', async () => {
  const p = sample(book, '2027-02-10'); p.note = 'SECRETNOTE'; p.intake.proof = 'SECRETPROOF'; const s = await K.encode(K.forClient(p, '2027-02-10')), q = await K.decode(s);
  assert.ok(s.length < 1800, 'link ' + s.length); console.log('       link length', s.length); assert.equal(q.intake.name, FIX.name); assert.deepEqual(q.months, p.months); assert.deepEqual(q.done, p.done);
  const all = JSON.stringify(q); for (const x of ['SECRETNOTE', 'SECRETPROOF', FIX.email, FIX.address]) assert.ok(!all.includes(x), x);
  assert.equal(await K.decode('zAAAA_broken_link'), null); assert.equal(await K.decode(s.slice(0, 200)), null); assert.equal(await K.decode('<script>'), null);
});
await t('a form link with our notes filled in; what the site brought in so far', async () => {
  assert.deepEqual(await K.decodeIntake(await K.encodeIntake(FIX)), FIX); assert.equal(await K.decodeIntake('junk'), null);
  const p = sample(book, '2027-02-10'), s = K.soFar(p); assert.equal(s.n, 77); assert.equal(s.months, 4); assert.equal(s.reviews, 7); assert.match(K.draft('renew', p, book, 'L').body, /77 calls and messages in the 4 months/); assert.equal(K.soFar(sample(book, '2027-02-10', 'build')), null);
});
await t('a hostile link cannot run anything: javascript: links, wrong types and unknown fields fall away', () => {
  const q = K.clean({ intake: { name: '<img onerror=x>', services: 'no' }, links: { draft: 'javascript:alert(1)', site: 'data:text/html,x' }, files: [{ name: 'a', url: 'javascript:1', state: 'zz' }, 5, null], done: { live: 'soon', deposit: '2027-02-31' }, months: { '2027-13': { calls: 1 }, '2027-01': { calls: 'x' } }, pkg: '__proto__' });
  assert.deepEqual(q.links, { draft: '', site: '' }); assert.equal(q.files.length, 1); assert.equal(q.files[0].url, ''); assert.deepEqual(q.done, {}); assert.deepEqual(q.months, {}); assert.equal(q.pkg, 'starter'); assert.equal(K.clean({ intake: {} }), null);
  assert.equal(K.safeUrl('drive.example.com/x'), 'https://drive.example.com/x'); assert.equal(K.safeUrl('https://a:b@example.com'), '');
});
await t('the desk: next move, money (samples and unpaid work never count as income)', () => {
  const p = K.newProject(FIX, book, '2027-01-04', 'c1'); p.sample = false; assert.equal(K.totals([p], book, '2027-01-04').monthly, 0); assert.equal(K.totals([p], book, '2027-01-04').open, 1500); assert.equal(K.nextMove(p, book, '2027-01-04').title, 'Waiting for the deposit'); assert.equal(C.fileName({ name: "Joe\u2019s Caf\u00e9" }), 'joes-cafe-intake.json');
  ['deposit', 'balance', 'live'].forEach((s) => K.setStep(p, s, true, '2027-01-12')); assert.equal(K.totals([p], book, '2027-02-01').monthly, 79); assert.equal(K.totals([p], book, '2027-02-01').open, 0); assert.match(K.nextMove(p, book, '2027-02-01').title, /January numbers/);
  assert.equal(K.totals([sample(book, '2027-02-01')], book, '2027-02-01').clients, 0);
  for (const k of ['welcome', 'deposit', 'remind', 'draft', 'live', 'report', 'renew']) { const d = K.draft(k, p, book, 'https://x.example/#p=1', '', '2027-02-01'); assert.ok(d.body.includes('https://x.example/#p=1') && !/undefined|null|NaN/.test(d.body), k); }
});
await t('pages: noindex, no tracker, no outside file, no word about the owner\'s other work; client text is always escaped', () => {
  for (const f of ['intake/index.html', 'intake/intake.js', 'intake/intakecore.js', 'intake/intake.css', 'portal/client.html', 'portal/client.js', 'portal/client.css', 'portal/clientcore.js', 'portal/kit.js', 'portal/kit.css', 'portal/sample.js', 'portal/desk.html', 'portal/desk.js']) {
    const s = rd('tools/web_public/agency/' + f); assert.ok(!/olympus|jarvis|trading|nasdaq|\bbots?\b|futures/i.test(s), f); assert.ok(!/src="https?:|href="https?:|@import|sendBeacon|XMLHttpRequest|method:\s*['"]POST/i.test(s), f); if (f.endsWith('.html')) assert.match(s, /noindex, nofollow/);
  }
});
console.log(`\n${n}/${n} passed`);
