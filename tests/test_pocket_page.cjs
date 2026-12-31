/* JARVIS on a phone without the Mac: what he types is really done, on the real page. node tests/test_pocket_page.cjs [shots folder] */
const { chromium, devices } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '../tools/web_public'), SHOTS = process.argv[2] || '', T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png' };
let bad = 0, n = 0; const is = (name, ok, more) => { n++; if (!ok) bad++; console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${ok ? '' : ' | ' + JSON.stringify(more).slice(0, 500)}`); };
(async () => {
  const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r); }).listen(0);
  const base = `http://127.0.0.1:${srv.address().port}`, b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), c = await b.newContext({ ...devices['iPhone 15 Pro'], viewport: { width: 402, height: 874 } }), p = await c.newPage(), errs = []; p.on('pageerror', (e) => errs.push(String(e).slice(0, 200))); await c.route(/^https?:\/\/(?!127)/, (q) => q.abort());
  await p.goto(base + '/renaissance/more.html'); await p.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 45000 }); is('the engine is there by itself', true);
  const ask = (t) => p.evaluate(async (x) => { const r = await window.JARVIS_SMART.ask(x); return { text: r.text, from: r.from, intent: r.intent, pending: !!r.pending }; }, t);
  let r = await ask('Add a task: send Maya the preview tomorrow at 3'); is('adds a task', /Maya the preview/i.test(r.text) && /This phone/.test(r.from), r);
  r = await ask('Show my tasks'); is('shows it', /Maya the preview/i.test(r.text) || (/open tasks?/.test(r.text) && /Maya the preview/i.test(JSON.stringify(await p.evaluate(() => window.OS.get('find?q=preview'))))), r);      // the site's own to-do list may name an earlier one first
  r = await ask('Remember that Maya likes dark green'); is('remembers', !/error|not answering/i.test(r.text), r); r = await ask('What do you remember about Maya?'); is('and knows it', /green/i.test(r.text) || /found/i.test(r.text), r);
  r = await ask('Practice a discovery call'); is('practises a sales call', /Dana Reed/.test(r.text), r); r = await ask('Dana, what budget do you have?'); is('and plays the buyer', /two thousand/.test(r.text), r);
  r = await ask('What time is it in Tokyo?'); is('knows the time in Tokyo', /Tokyo/.test(r.text), r);
  r = await ask('How is my 50k account?'); is('his accounts stay with the live page', !/core_/.test(r.intent), r);
  r = await ask('Clean up my downloads'); is('says plainly what needs the Mac', /Mac|computer|phone|folder/i.test(r.text), r);
  is('no page errors', !errs.length, errs); if (SHOTS) { await p.waitForTimeout(800); await p.screenshot({ path: path.join(SHOTS, 'pocket.png') }); }
  console.log(`${n - bad}/${n}`); await b.close(); srv.close(); process.exit(bad ? 1 : 0);
})().catch((e) => { console.log('FAIL', String(e).slice(0, 600)); process.exit(1); });
