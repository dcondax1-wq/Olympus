// The social studio's month, words and files (a-social 12-26). node tests/test_w26_a-social.mjs   (no browser, no network, 1 s)
import assert from 'node:assert/strict'; import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs'; import { execFileSync } from 'node:child_process'; import { tmpdir } from 'node:os'; import { join } from 'node:path';
const W = new URL('../tools/web_public/agency/social/', import.meta.url), C = await import(new URL('core.js', W)), { TRADES, LOOK } = await import(new URL('look.js', W)), P = await import(new URL('props.js', W));
const J = n => JSON.parse(readFileSync(new URL('packs/' + n + '.json', W), 'utf8')), common = J('common'), B = (t, x = {}) => ({ id: 't', trade: t, name: 'Test Shop', city: 'Frederick, MD', phone: '(301) 555-0142', site: 'test.example', answers: {}, ...x });
let n = 0; const ok = (v, m) => { n++; assert.ok(v, m); };
ok(P.contrast('#000000', '#FFFFFF') > 20);
for (const t of TRADES) {
  const pack = J(t); ok(LOOK[t] && P.PROPS[t], t);
  for (const s of LOOK[t].sets) ok(P.contrast(s[1], s[2]) >= 7 && P.contrast(s[2], s[4]) >= 4.5, `${t} ${s[0]}: type is readable on the light and extra fields`);
  for (let k = 0; k < 24; k++) for (const num of [12, 16, 20]) {
    const ym = C.shift('2027-01', k), b = B(t), A = C.plan(pack, common, b, ym, num); ok(A.length === num, `${t} ${ym}: ${A.length} of ${num}`);
    ok(A.every(p => p.date.startsWith(ym)) && A.every((p, i) => !i || A[i - 1].date <= p.date), 'in the month, in order'); ok(new Set(A.map(p => p.id)).size === num, 'ids'); if (num === 12) ok(new Set(A.map(p => p.h)).size === num, `${t} ${ym}: a line twice`);
    ok(JSON.stringify(A) === JSON.stringify(C.plan(pack, common, b, ym, num)), 'same input, same month');
    for (const p of A) { const c = C.caption(p, pack, b), g = C.caption(p, pack, b, 'google'); ok(!/[{}]|undefined|null|\*/.test(c + g), `${t}: ${c}`); ok(c.length < 1500 && c.split('#').length - 1 <= 6, 'length'); ok(!/#\w|555-0142/.test(g), 'Google: no tags, no phone'); if (p.calm) ok(!/555-0142|test\.example/.test(c), 'a day of respect never sells'); ok(!/—|guarantee(d)? (result|win)|\b\d+ years (of|in business)|#1|best in/i.test(c), c); }
  }
  { let last = new Set(); for (let k = 0; k < 12; k++) { const h = C.plan(pack, common, B(t), C.shift('2027-01', k), 12).filter(p => !p.hol).map(p => p.h); ok(!h.some(x => last.has(x)), `${t} ${k}: a line from last month came back: ${h.filter(x => last.has(x))}`); last = new Set(h); } }
  { const A = C.plan(pack, common, B(t), '2027-04', 12), three = C.sampler(A); ok(three.length === 3 && three.every(p => !p.ask && !p.hol), t + ': three samples, nothing to ask'); }
  const b = B(t), A = C.plan(pack, common, b, '2027-03', 20), Q = C.questions(A, b); for (const q of Q) { const A2 = C.plan(pack, common, B(t, { answers: { [q.q]: 'no' } }), '2027-03', 20); ok(!A2.some(p => p.ask === q.q), 'a no takes the claim out: ' + q.q); ok(C.waiting(q.post, b) && !C.waiting(q.post, B(t, { answers: { [q.q]: 'yes' } }))); }
}
{ const h = Object.fromEntries([2, 3, 4, 5, 9, 11, 12].flatMap(m => C.holidays(2027, m)).map(x => [x.key, x.date])); assert.equal(h.easter, '2027-03-28'); assert.equal(h.mothers_day, '2027-05-09'); assert.equal(h.memorial_day, '2027-05-31'); assert.equal(h.labor_day, '2027-09-06'); assert.equal(h.thanksgiving, '2027-11-25'); assert.equal(h.small_business_saturday, '2027-11-27'); }
{ const pack = J('law'), b = B('law'), A = C.plan(pack, common, b, '2027-02', 12); ok(A.every(p => C.caption(p, pack, b).includes('not legal advice')), 'law line'); const cal = C.ics(A, pack, b); ok((cal.match(/BEGIN:VEVENT/g) || []).length === 12 && cal.split('\r\n').every(l => new TextEncoder().encode(l).length <= 75), 'ics'); ok(C.csv([{ ...A[0], h: '=1+1' }], pack, b).includes("'=1+1"), 'no formula reaches Excel');
  const d = mkdtempSync(join(tmpdir(), 'soc-')), f = join(d, 'a.zip'); writeFileSync(f, Buffer.concat(C.zip([{ name: 'a b/é.txt', data: 'hello' }, { name: 'c.bin', data: new Uint8Array([1, 2, 3, 255]) }]).map(x => Buffer.from(x)))); const out = execFileSync('python3', ['-c', 'import zipfile,sys; z=zipfile.ZipFile(sys.argv[1]); assert z.testzip() is None; print(z.namelist(), z.read("c.bin"))', f], { encoding: 'utf8' }); ok(out.includes('a b/') && out.includes('\\xff'), out); rmSync(d, { recursive: true }); }
execFileSync('python3', ['-m', 'agency.content.packs_web', '--check'], { cwd: new URL('..', import.meta.url) }); n++;
console.log('social studio: ' + n + ' checks passed');
