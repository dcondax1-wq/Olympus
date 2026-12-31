/* THE FIRST SECONDS (12-31: an idea said four seconds after opening was answered from the research notes and lost): what has to be kept waits for the engine, on the very first visit and on the next.
   NODE_PATH=$(npm root -g) node tests/test_jarvis_first_seconds.cjs */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), WEB = path.join(__dirname, '../tools/web_public');
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.svg': 'image/svg+xml', '.wasm': 'application/wasm' };
let ok = 0, bad = 0; const is = (n, c, x) => { if (c) { ok++; console.log('PASS', n); } else { bad++; console.log('FAIL', n, '|', JSON.stringify(x)); } };
(async () => {
  const s = http.createServer((q, r) => { const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(WEB) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(0), U = `http://127.0.0.1:${s.address().port}/renaissance/more.html`;
  const b = await chromium.launch(), c = await b.newContext({ viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true }); await c.route((u) => !/^127\.0\.0\.1$/.test(u.hostname) && /^https?:$/.test(u.protocol), (r) => r.abort());
  const open = async () => { const p = await c.newPage(); await p.goto(U, { waitUntil: 'commit' }); await p.waitForFunction(() => window.JARVIS_SMART && window.JARVIS_SMART.ask, null, { timeout: 30000, polling: 50 }); await p.waitForTimeout(1200); return p; };          // nobody asks sooner than a second after opening
  const say = (p, t) => p.evaluate(async (t) => { const awake = !!window.OS, t0 = Date.now(), r = await window.JARVIS_SMART.ask(t); return { awake, ms: Date.now() - t0, text: String((r && r.text) || '') }; }, t);
  let p = await open(), r = await say(p, 'save this idea: a site that texts barbers their no shows'); is('the first visit: asked before the engine is awake', !r.awake, r); is('the idea is kept, every word', /a site that texts barbers their no shows/.test(r.text) && /list|PARK|DO\b/.test(r.text), r);
  r = await say(p, 'whats on my ideas list'); is('and it is there', /texts barbers their no shows/.test(r.text), r); await p.waitForTimeout(3000); await p.close();
  p = await open(); r = await say(p, 'remind me to call the vet about the limp tomorrow at 9'); is('the next visit: a reminder in the first second is kept', /vet about the limp/.test(r.text), r); r = await say(p, 'what are my tasks'); is('and it is on the tasks', /task/i.test(r.text) && !/No open task/i.test(r.text), r);
  console.log(`${ok}/${ok + bad}`); await b.close(); process.exit(bad ? 1 : 0);
})().catch((e) => { console.log('FAIL', String(e).slice(0, 400)); process.exit(1); });
