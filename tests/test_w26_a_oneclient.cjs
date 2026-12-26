// One client, every tool: a client saved on the client desk opens in each agency tool with one tap (real browser, no network beyond this machine).
// node tests/test_w26_a_oneclient.cjs   (under a minute)
const {chromium} = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', 'tools', 'web_public'), intake = JSON.parse(fs.readFileSync(path.join(__dirname, 'fixtures', 'w26_made_up_client.json')));
const T = {'.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.woff2': 'font/woff2'};
const srv = http.createServer((q, r) => { let p = path.join(ROOT, decodeURIComponent(q.url.split('?')[0])); if (p.startsWith(ROOT) && fs.existsSync(p) && fs.statSync(p).isDirectory()) p = path.join(p, 'index.html'); if (!p.startsWith(ROOT) || !fs.existsSync(p)) { r.writeHead(404); return r.end(); } r.writeHead(200, {'content-type': T[path.extname(p)] || 'application/octet-stream'}); fs.createReadStream(p).pipe(r); });
let bad = 0, n = 0; const ck = (t, ok, x) => { n++; if (!ok) bad++; console.log((ok ? '[PASS] ' : '[FAIL] ') + t + (ok || !x ? '' : '  ' + x)); };
const TOOLS = ['seo/index.html', 'ads/index.html', 'reviews/index.html', 'email/index.html', 'offers/index.html', 'offers/close.html', 'factory/make.html', 'social/index.html'].filter(f => fs.existsSync(path.join(ROOT, 'agency', f)));
srv.listen(0, '127.0.0.1', async () => {
  const base = `http://127.0.0.1:${srv.address().port}/agency/`, b = await chromium.launch();
  const run = async (f) => {
    const c = await b.newContext({viewport: {width: 402, height: 874}, isMobile: true, hasTouch: true}), p = await c.newPage(), err = []; p.on('pageerror', e => err.push(String(e)));
    try {
      await p.goto(base + f, {waitUntil: 'load'}); await p.waitForTimeout(500);
      ck(f + ': no client yet, nothing extra on the page', await p.locator('.onec').count() === 0);
      await p.evaluate(i => localStorage.setItem('agency.clients.v1', JSON.stringify({v: 1, list: [{id: 'c1', intake: i}]})), intake);
      await p.reload({waitUntil: 'load'}); await p.waitForSelector('.onec', {timeout: 8000, state: 'attached'}); await p.waitForTimeout(500);
      ck(f + ': no sideways scroll', await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await p.locator('.onec button').click({timeout: 8000}); await p.waitForTimeout(700);
      const seen = await p.evaluate(nm => document.body.innerText.includes(nm) || [...document.querySelectorAll('input,textarea')].some(e => e.value.includes(nm)), intake.name);
      const text = await p.evaluate(() => { const o = document.querySelector('.onec'); if (o) o.remove(); return document.body.innerText + [...document.querySelectorAll('input,textarea')].map(e => e.value).join(' '); });
      ck(f + ': one tap opens the client here', seen && text.includes(intake.name)); ck(f + ': no page error', !err.length, err[0]);
      if (process.env.SHOTS) await p.screenshot({path: path.join(process.env.SHOTS, f.replace(/\W/g, '_') + '.png')});
    } catch (e) { ck(f + ': opens', false, String(e).slice(0, 200)); }
    await c.close();
  };
  { // "Run the agency" has no list of its own any more: the client desk's clients are simply there, and ?client= opens one
    const c = await b.newContext({viewport: {width: 402, height: 874}, isMobile: true, hasTouch: true}), p = await c.newPage(), err = []; p.on('pageerror', e => err.push(String(e)));
    await p.goto(base + 'seo/', {waitUntil: 'load'}); await p.evaluate(i => localStorage.setItem('agency.clients.v1', JSON.stringify({v: 1, list: [{id: 'c1', intake: i}]})), intake);
    await p.goto(base + 'ops/?client=c1', {waitUntil: 'load'}); await p.waitForTimeout(700); ck('ops: the client is there without a tap', (await p.locator('#now').innerText()).includes(intake.name) && !err.length, err[0]);
    await p.goto(base + 'ads/?client=c1', {waitUntil: 'load'}); await p.waitForSelector('.onec a:not([hidden])', {timeout: 8000}); ck('a link from the client desk opens the client by itself, with a way back', (await p.locator('.onec a').getAttribute('href')).endsWith('portal/desk.html#c1') && !p.url().includes('client='));
    await c.close();
  }
  const q = [...TOOLS]; await Promise.all([0, 1, 2].map(async () => { while (q.length) await run(q.shift()); }));
  await b.close(); srv.close(); console.log(`\n${n - bad}/${n} passed`); process.exit(bad ? 1 : 0);
});
