// looks-b: the JARVIS seat in a hub's bottom line. node ask.cjs
const http = require('http'), fs = require('fs'), path = require('path'), { chromium } = require('playwright'), WEB = path.resolve(__dirname, '../../../tools/web_public');
const M = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml' };
const s = http.createServer((q, r) => fs.readFile(path.join(WEB, decodeURIComponent(q.url.split('?')[0])), (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': M[path.extname(q.url.split('?')[0])] || 'application/octet-stream' }); r.end(b); }));
let bad = 0; const ok = (n, v, x) => { if (!v) bad++; console.log((v ? '[PASS] ' : '[FAIL] ') + n + (v ? '' : ' ' + JSON.stringify(x))); };
s.listen(0, async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const open = async (w, h) => { const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 900, isMobile: w < 900 }), p = await c.newPage(); p.on('pageerror', (e) => ok('no page error', false, String(e))); await p.goto('http://127.0.0.1:' + s.address().port + '/renaissance/hubs/chips.html'); await p.waitForFunction('window.HUB && HUB.ready', null, { timeout: 40000 }); return p; };
  const p = await open(390, 844), st = () => p.evaluate(() => { const h = JARVIS_ANY.root.host, q = (e) => e && e.getBoundingClientRect().width; return { open: h.hasAttribute('data-open'), float: q(JARVIS_ANY.root.querySelector('.b')), asks: document.querySelectorAll('.hub-ask').length, star: q(document.querySelector('.hub-star')), inert: !!document.body.inert }; });
  await p.waitForSelector('.hub-ask'); let v = await st(); ok('one seat, no floating button', v.asks === 1 && !v.float, v); ok('star waits', !v.star, v);
  await p.tap('.hub-ask'); await p.waitForTimeout(1500); v = await st(); ok('a tap opens JARVIS', v.open, v); await p.screenshot({ path: process.argv[2] || '/tmp/ask.jpg', type: 'jpeg' });
  await p.evaluate(() => JARVIS_ANY.close()); await p.waitForTimeout(900); v = await st(); ok('he closes, the page answers again', !v.open && !v.inert, v);
  await p.tap('.hub-more'); await p.waitForTimeout(700); v = await st(); ok('the open sheet has the star and the seat', v.star >= 43 && v.asks === 1, v);
  const m = await open(1440, 900); await m.waitForFunction('window.JARVIS_ANY && JARVIS_ANY.root && !JARVIS_ANY.root.host.hasAttribute("data-away")', null, { timeout: 30000 }); const w = await m.evaluate(() => ({ f: JARVIS_ANY.root.querySelector('.b').getBoundingClientRect().width, a: (document.querySelector('.hub-ask') || { offsetWidth: 0 }).offsetWidth })); ok('a Mac keeps the corner button', w.f > 40 && !w.a, w);
  await b.close(); s.close(); process.exit(bad ? 1 : 0);
});
