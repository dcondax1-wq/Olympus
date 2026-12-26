/* Campaigns (12-26, lane a-email): the words, the email, the checks, the zip. No network, no browser, a second or two.
     node tests/test_w26_a-email.mjs */
import assert from 'node:assert/strict';
import { readFileSync, mkdtempSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = join(dirname(fileURLToPath(import.meta.url)), '../tools/web_public/agency/email');
const M = await import('file://' + HERE + '/mailcore.js'), { art } = await import('file://' + HERE + '/art.js'), { toShop } = await import('file://' + HERE + '/cli.mjs');
let n = 0; const t = (name, fn) => { fn(); n++; console.log('[PASS]', name); };
const full = (trade, x = {}) => ({ trade, name: 'Test Shop', phone: '(301) 555-0100', email: 'a@example.com', address: '1 Test St, Frederick, MD 21701', city: 'Frederick', link: 'example.com/book', review: 'https://example.com/r', consent: true, asks: Object.fromEntries(Object.keys(M.flowsOf(trade)).flatMap((f) => M.askFor(trade, f)).map((q) => [q, true])), ...x });
const IDS = ['welcome', 'quote', 'winback', 'winter', 'spring', 'summer', 'fall', 'reminder', 'thanks'];

t('12 trades, 9 written flows each, and with real details nothing is left open', () => {
  assert.equal(M.TRADES.length, 12); let msgs = 0;
  for (const tr of M.TRADES) { const f = M.flowsOf(tr); assert.deepEqual(Object.keys(f), IDS, tr);
    for (const id of IDS) { msgs += f[id].length; const c = M.check(full(tr), id, f[id], { today: '2026-12-26' }).filter((x) => /^Message/.test(x.t) || x.level === 'stop'); assert.deepEqual(c, [], `${tr} ${id}: ${JSON.stringify(c)}`); } }
  assert.ok(msgs > 230, String(msgs));
});
t('no two emails of one trade share a subject', () => {
  const seen = {}; for (const tr of M.TRADES) for (const [id, l] of Object.entries(M.flowsOf(tr))) for (const m of l) if (m.kind === 'email') { const k = tr + '|' + m.subject; assert.ok(!seen[k], k); seen[k] = 1; }
});
t('every email carries the ad line, the address and a way out, on every platform', () => {
  for (const tr of M.TRADES) for (const l of Object.values(M.flowsOf(tr))) for (const m of l) if (m.kind === 'email') for (const p of ['mailchimp', 'klaviyo', 'brevo', 'plain']) {
    const h = M.renderEmail(m, full(tr), { platform: p }); assert.match(h, tr === 'law' ? /Attorney advertising/ : /This is an advertisement/); assert.ok(h.includes('1 Test St, Frederick')); assert.ok(/Unsubscribe<\/a>/.test(h));
    if (M.PLATFORMS[p].unsub) assert.ok(h.includes(`href="${M.PLATFORMS[p].unsub}"`), p); assert.ok(h.length < 102000, 'Gmail cuts a mail at 102 KB'); assert.ok(!/\{(name|shop|city|phone|link|review|signer)\}|undefined|<script|data-i=/.test(h.replace(/\{\{[^}]*\}\}/g, '')), tr + m.subject); }
});
t('every text names the shop, ends with STOP and fits in one', () => {
  for (const tr of M.TRADES) for (const l of Object.values(M.flowsOf(tr))) for (const m of l) if (m.kind === 'text') { const s = M.textOut(m, full(tr), { first: 'Samantha' }); assert.ok(s.startsWith('Test Shop: ') && s.endsWith(M.STOP)); assert.equal(M.parts(s).parts, 1, s); }
  assert.equal(M.parts('a'.repeat(161)).parts, 2); assert.equal(M.parts('\u2019' + 'a'.repeat(70)).parts, 2); assert.equal(M.parts('€').chars, 2);
});
t('the checks stop what must not go out', () => {
  const has = (s, f, l, re) => assert.ok(M.check(s, f, l, { today: '2026-12-26' }).some((c) => c.level === 'stop' && re.test(c.t)), String(re));
  const w = M.clone(M.flowsOf('barber').welcome); has({ trade: 'barber' }, 'welcome', w, /postal address/); has(full('barber', { consent: false }), 'welcome', w, /in writing/); has(full('barber', { asks: {} }), 'welcome', w, /is this true/);
  w[0].subject = 'Re: your visit'; w[1].hour = 21; has(full('barber'), 'welcome', w, /pretends/); has(full('barber'), 'welcome', w, /8 in the morning/);
  has(full('barber', { offer: { on: 1, t: '$5 off' } }), 'welcome', w, /end date/); has(full('barber', { offer: { on: 1, t: '$5 off', ends: '2026-12-01' } }), 'welcome', w, /has ended/); 
  const of = full('barber', { offer: { on: 1, t: '$5 off', ends: '2027-02-01' } }), th = M.flowsOf('barber').thanks.find((m) => m.kind === 'email');   // never an offer next to a review request
  assert.ok(M.renderEmail(M.flowsOf('barber').winter[0], of).includes('$5 off')); assert.ok(!M.renderEmail({ ...M.flowsOf('barber').winter[0], nooffer: true }, of).includes('$5 off')); assert.ok(!M.renderEmail(th, of).includes('$5 off') && !M.renderPlain(th, of).includes('$5 off'));
});
t('typed text cannot break out of an email', () => {
  const m = M.clone(M.flowsOf('cafe').welcome[0]); m.blocks.push({ type: 'btn', t: '<img src=x onerror=1>', to: 'url', url: 'javascript:alert(1)' });
  const h = M.renderEmail(m, full('cafe', { name: '<script>x</script>"' })); assert.ok(!/<script|<img src=x|javascript:/.test(h)); assert.equal(M.safeUrl('javascript:x'), ''); assert.equal(M.safeUrl('a.com'), 'https://a.com');
});
t('button words can be read on any colour', () => { for (const c of ['#FFFFFF', '#000000', '#777777', '#FF7F50', '#8DBF84', '#3D7BF2']) { assert.ok(M.contrast(c, M.inkOn(c)) >= 4.5, c); assert.ok(M.contrast(M.readable(c), '#FFFFFF') >= 4.5, c); } for (const L of Object.values(M.LOOKS)) assert.ok(M.contrast(L.band, L.on) >= 4.5, L.name); });
t('the pictures: 12 drawings, no serif, no script, ids do not clash', () => { for (const tr of M.TRADES) { const a = art(tr, { flow: 'winter' }); assert.ok(a.length > 1500 && !/<script|NaN|undefined/.test(a), tr); const ids = [...a.matchAll(/id="([^"]+)"/g)].map((x) => x[1]); assert.equal(new Set(ids).size, ids.length, tr); } });
const files = await M.pack(full('barber'), ['welcome', 'seasonal'], { platform: 'klaviyo', pic: async () => new Uint8Array([1, 2, 3]) });
t('the pack: a real zip with the proof, the schedule, the texts and the drafts', () => {
  const names = files.map((f) => f.name.replace(/^[^/]+\//, '')); for (const x of ['START-HERE.txt', 'proof.html', 'schedule.csv', 'texts.csv', 'images/welcome.jpg', 'welcome/1-email-day-0.html', 'welcome/1-email-day-0.eml', 'winter/2-text-day-6.txt']) assert.ok(names.includes(x), x);
  const eml = files.find((f) => f.name.endsWith('1-email-day-0.eml')).data; assert.match(eml, /^From: Test Shop <a@example\.com>\r\nTo: \r\n/); assert.match(eml, /X-Unsent: 1/); assert.match(eml, /Content-ID: <hero>/);
  const p = join(mkdtempSync(join(tmpdir(), 'mail-')), 'a.zip'); writeFileSync(p, M.zip(files)); const py = process.platform === 'win32' ? 'python' : 'python3';
  assert.equal(execFileSync(py, ['-c', 'import zipfile,sys;z=zipfile.ZipFile(sys.argv[1]);print(z.testzip(),len(z.namelist()))', p]).toString().trim(), `None ${files.length}`);
});
t('the command line takes an intake file', () => { assert.equal(toShop({ trade: 'Pet grooming', business: 'X', town: 'Y' }).trade, 'grooming'); assert.equal(toShop({ trade: 'Heating and air' }).trade, 'hvac'); assert.equal(toShop({ trade: 'Landscaper' }).trade, 'landscaping');
  assert.equal(toShop({ trade: 'cafe', address: '1 Main St', town: 'Frederick', state: 'MD', zip: '21701' }).address, '1 Main St, Frederick, MD 21701'); assert.throws(() => toShop({ trade: 'florist' }), /no campaigns/); });
t('the page never sends: no request code in any file', () => { for (const f of ['email.js', 'mailcore.js', 'art.js', 'copy.js', 'cli.mjs']) assert.ok(!/\bfetch\(|XMLHttpRequest|sendBeacon|WebSocket|smtp/i.test(readFileSync(join(HERE, f), 'utf8')), f); });
console.log(`${n} passed`);
