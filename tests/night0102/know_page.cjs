// KNOW on the real page (402 wide, no key, no network): a talk of one thread, reload in the middle, two sentences at once, a new one before the old answer is there, nonsense.
// node tests/night0102/know_page.cjs      needs the three wire lines of know.md (BRAIN's front.js and extra/index.js)
const fs = require('fs'), path = require('path'), http = require('http'), { chromium } = require('playwright');
const WEB = process.env.WEB || path.resolve(__dirname, '../../tools/web_public'), T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml' };
let n = 0, bad = 0; const ok = (c, what, got) => { n++; if (!c) { bad++; console.log('FAIL', what, '->', String(got).slice(0, 200)); } };
(async () => {
  const srv = http.createServer((q, r) => { const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }); await new Promise((d) => srv.listen(0, d)); const at = `http://127.0.0.1:${srv.address().port}`;
  const b = await chromium.launch({}), x = await b.newContext({ viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true, serviceWorkers: 'block' }), p = await x.newPage(), E = []; await x.route((u) => u.origin !== at, (r) => r.abort()); p.on('pageerror', (e) => E.push(String(e)));
  const open = async () => { await p.goto(`${at}/renaissance/more.html`, { waitUntil: 'load' }); await p.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 60000, polling: 100 }); await p.waitForTimeout(500); };
  const ask = (q) => p.evaluate(async (q) => { const r = await window.JARVIS_SMART.ask(q); return (r && r.text) || ''; }, q), talk = async (L) => { for (const [q, rx] of L) { const t = await ask(q); if (rx) ok(rx.test(t), q, t); } };
  await open(); await talk([['whats 15% of 2400 then split by 3', /^120 each/], ['and after another 10%', /^108/], ['i want to quit smoking', null], ['i failed twice already', /data/], ['i owe 8000 on a card at 24%', null], ['what if i pay 400 a month', /26 months/]]);
  await open(); await talk([['what if i pay 500', /20 months/]]);          // the page was loaded again in the middle
  const two = await p.evaluate(() => Promise.all(['how do i write a resume', 'is the earth flat'].map((q) => window.JARVIS_SMART.ask(q).then((r) => r.text)))); ok(/One page/.test(two[0]) && /ball/.test(two[1]), 'two at once', two.join(' | '));
  const late = await p.evaluate(async () => { window.JARVIS_SMART.ask('why is the ocean salty'); await new Promise((d) => setTimeout(d, 40)); return (await window.JARVIS_SMART.ask('my boss wants me to work saturday but i have plans')).text; }); ok(/^You may say no/.test(late), 'a new one before the old answer', late);
  for (const q of ['asdf qwer zxcv', '????', '%%% 12 of', 'split by', 'what if']) { const t = await ask(q); ok(t && !/undefined|NaN|null|\[object/.test(t), `nonsense ${q}`, t); }
  ok(!E.length, 'page errors', E.join(' | ')); await b.close(); srv.close(); console.log(`${n - bad}/${n} know page`); process.exit(bad ? 1 : 0);
})().catch((e) => { console.error(String(e).slice(0, 400)); process.exit(1); });
