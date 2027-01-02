/* A page that comes late is no error.   node tests/test_late_slide.cjs   (~15 s, no network)
 * The browser gives the slide between two pages 4 seconds from the new page's start. A page that is not on the screen by then (slow phone, slow line, busy machine) is shown without the slide, and the
 * slide's promise fails BEFORE `pagereveal`, which then comes empty: a listener there never sees it. theme.js takes the promise as soon as it runs. It lets exactly that one message pass in silence:
 * every other failure still shows. Found 2027-01-01 on the Agency's quiet door. Pages nobody touched that day had it too, so Home to Planner is in here. */
const http = require('http'), fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const WEB = path.join(__dirname, '..', 'tools', 'web_public'), TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png' };
let bad = 0; const check = (name, ok, info) => { if (!ok) bad++; console.log(`[${ok ? 'PASS' : 'FAIL'}] ${name}${ok ? '' : '  ' + JSON.stringify(info).slice(0, 400)}`); };
(async () => {
  const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), f = path.join(WEB, u), late = !u.endsWith('/hs.css') ? 0 : /late/.test(q.headers.referer || '') ? 5200 : /odd/.test(q.headers.referer || '') ? 1500 : 0;      // the style sheet holds the new page back
    setTimeout(() => fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'Content-Type': TYPE[path.extname(f)] || 'application/octet-stream', 'Cache-Control': 'no-store' }); r.end(e ? '' : d); }), late); });
  await new Promise((k) => srv.listen(0, '127.0.0.1', k)); const O = `http://127.0.0.1:${srv.address().port}`, b = await chromium.launch();
  /** from one page to the next by a tap; plant = something put into the new page before its own scripts */
  async function go(from, to, plant) {
    const x = await b.newContext({ viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true, serviceWorkers: 'block' }), errs = []; await x.route((u) => u.origin !== O, (r) => r.abort());
    await x.addInitScript(() => { Object.defineProperty(navigator, 'webdriver', { get: () => false }); addEventListener('pagereveal', (e) => { window.__slide = e.viewTransition ? 'yes' : 'no'; const v = e.viewTransition; if (v) setTimeout(() => { window.__slide = [...v.types].join(); });      /* after every listener has named it */ }); });
    if (plant) await x.addInitScript(plant); const p = await x.newPage(); await p.goto(`${O}/renaissance/${from}`, { waitUntil: 'load' }); await p.waitForTimeout(900); p.on('pageerror', (e) => errs.push(`${e.name}: ${e.message}`));
    await p.evaluate((t) => { const a = Object.assign(document.createElement('a'), { href: t, textContent: 'go' }); document.body.append(a); setTimeout(() => a.click(), 0); }, to);
    await p.waitForURL((u) => u.pathname + u.search === `/renaissance/${to}`, { waitUntil: 'load', timeout: 30000 }); await p.waitForTimeout(1200);
    const o = { slide: await p.evaluate(() => window.__slide), errs, body: await p.evaluate(() => document.body.innerText.trim().length) }; await x.close(); return o;
  }
  const [door, plan, soon, boom, same, odd] = await Promise.all([
    go('agency.html', 'agency-all.html?late=1'), go('home.html', 'planner.html?late=1'), go('agency.html', 'agency-all.html'),
    go('agency.html', 'agency-all.html?late=2', () => { if (location.search === '?late=2') Promise.reject(new Error('something else broke')); }),
    go('agency.html', 'agency-all.html?late=3', () => { if (location.search === '?late=3') Promise.reject(new DOMException('Page already revealed', 'InvalidStateError')); }),      // the same words from another promise
    go('agency.html', 'agency-all.html?odd=1', () => { if (location.search === '?odd=1') Object.defineProperty(document, 'activeViewTransition', { value: { ready: new Promise((_, no) => setTimeout(() => no(new DOMException('another reason', 'InvalidStateError')), 800)) } }); }),      // the slide fails for another reason before the page is shown
  ]);
  for (const [n, o] of [['the Agency\'s quiet door', door], ['Home to the Planner', plan]]) check(`${n}, 5 s late: the browser dropped the slide, the page is there, and there is no page error`, o.slide === 'no' && o.body > 100 && !o.errs.length, o);
  check('in time: the page slides in as before', soon.slide === 'oly-push' && !soon.errs.length, soon);
  check('late, and something else breaks: that still shows, and only that', boom.errs.length === 1 && /something else broke/.test(boom.errs[0]), boom);
  check('late, and another promise fails with the same words: that still shows', same.errs.length === 1 && /already revealed/.test(same.errs[0]), same);
  check('the slide fails for any other reason before the page is shown: that still shows, once', odd.errs.length === 1 && /another reason/.test(odd.errs[0]), odd);
  await b.close(); srv.close(); console.log(`${6 - bad}/6 passed`); process.exit(bad ? 1 : 0);
})();
