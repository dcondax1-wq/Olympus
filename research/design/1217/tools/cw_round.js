// One round of Home colorways: contrast check + phone screenshots of the real Deck (d5.html) in each colorway.
// Usage (from the repo root, after `python3 research/design/1217/tools/build.py d5`):
//   node research/design/1217/tools/cw_round.js 1            -> audit table + shots/cw/<id>.webp (540 px wide)
//   node research/design/1217/tools/cw_round.js 1 --audit    -> only the contrast table
//   node research/design/1217/tools/cw_round.js 1 --only=ice,mint
// Exit 1 if any colorway fails a contrast check (text 4.5:1, main text 7:1 on the page, icons 3:1).
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const { execFileSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');
const CW = require(path.join(ROOT, '_kit/cw.js'));
const ROUNDS = JSON.parse(fs.readFileSync(path.join(ROOT, '_kit/cw_rounds.json'), 'utf8')).rounds;
const n = Number(process.argv[2] || 1);
const args = process.argv.slice(3);
const AUDIT_ONLY = args.includes('--audit');
const onlyArg = (args.find(a => a.startsWith('--only=')) || '').slice(7);
const round = ROUNDS.find(r => r.n === n);
if (!round) { console.error('no round', n); process.exit(2); }
const seeds = round.seeds.filter(s => !onlyArg || onlyArg.split(',').includes(s.id));

let bad = 0;
for (const s of seeds) {
  const rows = CW.audit(s), fails = rows.filter(r => !r.ok);
  const d = CW.derive(s);
  const low = rows.reduce((m, r) => (r.ratio / r.min < m.ratio / m.min ? r : m), rows[0]);
  console.log((fails.length ? 'FAIL ' : 'ok   ') + s.id.padEnd(13) + d.scheme.padEnd(6) +
    ' lowest ' + low.where + '/' + low.what + ' ' + low.ratio + ' (min ' + low.min + ')' +
    (fails.length ? '  -> ' + fails.map(r => r.where + '/' + r.what + ' ' + r.ratio).join(', ') : ''));
  bad += fails.length;
}
if (AUDIT_ONLY) process.exit(bad ? 1 : 0);

(async () => {
  const OUT = path.join(ROOT, 'shots/cw');
  fs.mkdirSync(OUT, { recursive: true });
  const file = path.join(ROOT, 'd5.html');
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, reducedMotion: 'reduce' });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  for (const s of seeds) {
    await page.goto('file://' + file + '?shot=1&k=' + s.id + '#cw=' + CW.enc(s)); // a new query each time: a hash-only change would not reload
    await page.waitForLoadState('load');
    await page.evaluate(() => document.fonts && document.fonts.ready);
    await page.waitForTimeout(350);
    const st = await page.evaluate(() => ({ cw: document.documentElement.getAttribute('data-cw'), mode: document.querySelector('.device').classList.contains('is-open') }));
    if (st.cw !== s.id) errors.push(s.id + ': colorway not applied (' + st.cw + ')');
    if (st.mode) errors.push(s.id + ': opened a card instead of Home');
    const png = path.join(OUT, s.id + '.png');
    await page.screenshot({ path: png });
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', png, '-vf', 'scale=540:-1:flags=lanczos', '-c:v', 'libwebp', '-quality', '82', path.join(OUT, s.id + '.webp')]);
    fs.unlinkSync(png);
    process.stdout.write('.');
  }
  await browser.close();
  console.log('\nshots:', seeds.length, 'in', OUT, ' ERRORS', JSON.stringify(errors));
  process.exit(bad || errors.length ? 1 : 0);
})();
