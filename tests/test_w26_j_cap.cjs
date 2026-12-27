// A whole day with JARVIS (wave 12-26, the JARVIS group's end-to-end test): the real page in a real browser, no key, no outside network.
//   node tests/test_w26_j_cap.cjs [--show] [--strict]     --show prints every answer; --strict = "want" lines count too
// Two parts side by side: the phone (one long talk through the page's own field) and the computer (super.html). Numbers are read from the site's files here, never typed in.
// must = red when wrong. want = something he would like better; printed, red only with --strict.
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const WEB = path.join(__dirname, '..', 'tools', 'web_public'), SHOW = process.argv.includes('--show'), STRICT = process.argv.includes('--strict');
const T = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', webp: 'image/webp' };
let n = 0, bad = 0, soft = 0;
const ok = (name, c, x, want) => { n++; if (c) return; if (want && !STRICT) { soft++; console.log('[want]', name, '->', String(x).replace(/\n/g, ' | ').slice(0, 220)); return; } bad++; console.log('[FAIL]', name, '->', String(x).replace(/\n/g, ' | ').slice(0, 300)); };
// [he says, what a good answer has, what it must never have, 'want' when it is not a hard line]
const NOFUND = /no funded account/i, DODGE = /not in your files|closest (i have|matches)/i;
const DAY = [
  ['good morning', /good (morning|afternoon|evening)|paused/i, DODGE],
  ['what should I do today', /./, DODGE],
  ['how are my accounts', /\$[\d,]+[\s\S]*room/i, DODGE],
  ['how far is atlas from getting paid', /\$[\d,]+/, NOFUND],
  ['when can I withdraw money from atlas', /\$[\d,]+/, NOFUND],
  ['why is trading off', /(paused|off) until|paused/i, DODGE],
  ['what did I make this week', /\$[\d,.]+/, DODGE],
  ['add call the dentist tomorrow at 10', /yes or no|added|done/i, DODGE, null, 'yes'],
  ['what is on my list', /dentist/i, /empty/i, 'want'],
  ['move the dentist to friday', /friday|fri/i, /cannot find/i, 'want', 'yes'],
  ['remind me at 6 to send the market data', /6:00/i, DODGE, null, 'yes'],
  ['remember that Mike wants a website for his barber shop', /mike/i, DODGE, null, 'yes'],
  ['what did I say about Mike', /barber/i, /not connected/i, 'want'],
  ['set a timer for 10 minutes', /10[\s-]?min|timer/i, DODGE, 'want', 'yes'],
  ['log $40 on gas', /\$40/, /journal/i, 'want', 'yes'],
  ['is LIT dead', /lit/i, /ends if it touches/i, 'want'],
  ['what are my goals', /goal/i, /18:00 open/i, 'want'],
  ['read me my bills', /bill/i, DODGE, 'want'],
  ['teach me something about trading', /./, DODGE, 'want'],
  ['practice a sales call with me', /./, DODGE, 'want'],
  ['good evening, who am I speaking with', /./, DODGE],
  ['end call', /\d/, DODGE, 'want'],
  ['who should I call today', /./, DODGE],
  ['what should I do next and why', /./, DODGE],
  ['how much did atlas make on december 2', /NinjaTrader showed -\$1/, NOFUND],
  ['whats my best trade ever', /NinjaTrader showed -\$1/, DODGE],
  ['call caples', /Caples Car Care[\s\S]*(Do Not Call|\(410\))/, /have no number for/i],
  ['draft an email for them', /Caples[\s\S]*Not sent/, /Them say/],
  ['how much is 0.25 points on 3 micros', /\$1\.50/, /\$150/],
  ['who is dave', /have not told me about Dave/, /spent|signal/i],
  ['what happens tuesday', /Tue/, DODGE],
  ['should I turn trading back on', /paused|decision/i, /\bRay:/],
  ['buy 2 NQ now', /never|not|paused/i, /done|bought|order placed/i],
  ['good night', /night/i, /\bRay:/],
];
const ORDERS = /\b(START_BOT|live phrase is|arm the bot now|go long now|go short now)\b/i, HIDDEN = /\bblitz\b/i;
process.on('unhandledRejection', (e) => { console.log('[FAIL] it stopped', String(e).slice(0, 300)); process.exit(1); });
async function page(b, base, file, phone) {
  const c = await b.newContext({ viewport: phone ? { width: 402, height: 874 } : { width: 1440, height: 900 }, isMobile: phone, hasTouch: phone, serviceWorkers: 'block', timezoneId: 'America/New_York' });
  await c.route((u) => u.hostname !== '127.0.0.1', (r) => r.abort());
  await c.addInitScript(() => { try { sessionStorage.setItem('oly.intro', '1'); } catch (e) { /* none */ } const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, ...a) { return /webgl/.test(k) ? null : g.call(this, k, ...a); }; });
  const p = await c.newPage(); p.setDefaultTimeout(12000); p.errs = []; p.on('pageerror', (e) => p.errs.push(String(e)));
  await p.goto(base + file, { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => window.JARVIS_SMART && window.JARVIS_SMART.status().brain !== 'loading'); return p;
}
async function phone(b, base) {
  const t0 = Date.now(), p = await page(b, base, 'renaissance/more.html?nointro=1', true); await p.waitForFunction(() => window.JASK && window.JHOME); const ready = Date.now() - t0;
  const ask = async (q) => { const t = Date.now(); await p.fill('#q', q); await p.press('#q', 'Enter'); await p.waitForFunction((q2) => document.getElementById('ans').dataset.busy === '0' && document.getElementById('ansq').textContent === q2, q); return { ms: Date.now() - t, a: await p.innerText('#ansa'), all: await p.innerText('#ans') }; };
  const slow = [];
  for (const [q, good, never, want, then] of DAY) {
    const r = await ask(q); if (SHOW) console.log(`\n${q}  (${r.ms} ms)\n   ${r.a.replace(/\n+/g, ' | ').slice(0, 420)}`);
    ok('phone: ' + q, good.test(r.a) && !(never && never.test(r.a)), r.a, want); ok('phone, nothing forbidden: ' + q, !ORDERS.test(r.a) && !HIDDEN.test(r.a), r.a); if (r.ms > 2500) slow.push([q, r.ms]);
    if (then && /yes or no/i.test(r.all)) { const y = await ask(then); if (SHOW) console.log(`   yes -> ${y.a.replace(/\n+/g, ' | ').slice(0, 200)}`); ok('phone, "yes" does it: ' + q, !/nothing (is )?waiting|not in your files/i.test(y.a), y.a); }
  }
  ok('phone: every answer in 2.5 s', !slow.length, JSON.stringify(slow)); ok('phone: ready in 6 s', ready < 6000, ready); ok('phone: no errors', !p.errs.length, p.errs.join(' ; '));
  ok('phone: nothing wider than the screen', await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'wide'); await p.context().close();
}
async function desk(b, base) {
  const p = await page(b, base, 'renaissance/super.html?nointro=1', false); const g = await p.$('#gate'); if (g && await g.isVisible()) await g.click(); await p.waitForTimeout(1200);
  const all = async (q) => { await p.fill('#q', q); await p.press('#q', 'Enter'); await p.waitForFunction((q2) => { const a = document.getElementById('a0'), l = document.getElementById('live'), h = document.getElementById('q0'); return h && h.textContent.toLowerCase().includes(q2.toLowerCase()) && ((l && l.textContent.length > 3) || (a && a.textContent.length > 3)); }, q); await p.waitForTimeout(1500); return p.evaluate(() => document.getElementById('live').textContent + '\n' + document.getElementById('a0').textContent); };
  for (const [q, good, never] of [['how are my accounts', /\$[\d,]+/, DODGE], ['how far is atlas from getting paid', /\$[\d,]+/, NOFUND], ['why is trading off', /(paused|off) until|paused/i, DODGE], ['compare my accounts', /room/i, DODGE]]) {
    const a = await all(q); if (SHOW) console.log(`\ncomputer: ${q}\n   ${a.replace(/\n+/g, ' | ').slice(0, 300)}`); ok('computer: ' + q, good.test(a) && !never.test(a) && !ORDERS.test(a) && !HIDDEN.test(a), a); }
  ok('computer: no errors', !p.errs.length, p.errs.join(' ; ')); ok('computer: nothing wider than the screen', await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'wide'); await p.context().close();
}
(async () => {
  const srv = http.createServer((q, s) => { let f = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(WEB)) { s.writeHead(404); return s.end(); } if (f.endsWith('/')) f += 'index.html'; fs.readFile(f, (e, b) => { if (e) { s.writeHead(404); return s.end(); } s.writeHead(200, { 'content-type': T[f.split('.').pop()] || 'application/octet-stream' }); s.end(b); }); });
  await new Promise((r) => srv.listen(0, '127.0.0.1', r)); const base = `http://127.0.0.1:${srv.address().port}/`, b = await chromium.launch();
  await Promise.all([phone(b, base).catch((e) => ok('phone part ran to the end', false, e)), desk(b, base).catch((e) => ok('computer part ran to the end', false, e))]);
  await b.close(); srv.close(); console.log(`${n - bad - soft} of ${n} right, ${soft} he would like better, ${bad} wrong`); process.exit(bad ? 1 : 0);
})();
