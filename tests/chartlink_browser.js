// The whole way in a real browser (tests/test_chartlink.py g): the Olympus site at its real name, the real server.py behind a made "tailscale serve"
// (TLS + its headers), a tick file that grows, the PC's real QR page. node tests/chartlink_browser.js <bot port> <work dir> <qr page> <tick file>
const https = require('https'), http = require('http'), fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const [PORT, WORK, QR, TICKS] = [+process.argv[2], process.argv[3], process.argv[4], process.argv[5]];
const WEB = path.join(__dirname, '../tools/web_public'), SITE = 'dcondax1-wq.github.io', PC = 'olympus-pc.tail1234.ts.net';
let fails = 0; const check = (n, ok, d) => { if (!ok) fails++; console.log((ok ? '  ok  ' : '[FAIL] ') + 'g. ' + n + (ok ? '' : '  -> ' + JSON.stringify(d === undefined ? null : d).slice(0, 300))); };
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png' };
(async () => {
  execFileSync('openssl', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', WORK + '/k.pem', '-out', WORK + '/c.pem', '-days', '2', '-subj', '/CN=test'], { stdio: 'ignore' });
  const cert = { key: fs.readFileSync(WORK + '/k.pem'), cert: fs.readFileSync(WORK + '/c.pem') }, siteSaw = [];
  const site = https.createServer(cert, (q, s) => { siteSaw.push(q.url + ' ' + (q.headers.referer || '')); const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); if (q.url === '/probe.html') { s.writeHead(200, { 'content-type': 'text/html' }); return s.end('<script src="/nq/chartdata.js"></script>'); }
    if (!f.startsWith(WEB) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { s.writeHead(404); return s.end(); } s.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(s); }).listen(0);
  const pcSaw = []; let up = true;
  const serve = https.createServer(cert, (q, s) => { if (!up) return q.socket.destroy(); pcSaw.push([q.method, q.url, q.headers]);
    const p = http.request({ host: '127.0.0.1', port: PORT, path: q.url, method: q.method, headers: { ...q.headers, 'x-forwarded-for': '100.101.102.103', 'x-forwarded-host': q.headers.host, 'x-forwarded-proto': 'https', 'tailscale-user-login': 'owner@example.com' } }, (r) => { s.writeHead(r.statusCode, r.headers); r.pipe(s); });
    p.on('error', () => s.destroy()); q.pipe(p); }).listen(0);
  let px = 21000; const tick = setInterval(() => { let o = ''; const t = Date.now(); for (let i = 0; i < 20; i++) { px += [-0.25, 0, 0.25][Math.floor(Math.random() * 3)]; o += `${t - 20 + i},${px.toFixed(2)},2,${(px - 0.25).toFixed(2)},${px.toFixed(2)}\n`; } fs.appendFileSync(TICKS, o); }, 1000);
  const { chromium } = require('playwright'), rules = `MAP ${SITE}:443 127.0.0.1:${site.address().port}, MAP evil.example:443 127.0.0.1:${site.address().port}, MAP ${PC}:8444 127.0.0.1:${serve.address().port}`;
  const start = (more = []) => chromium.launch({ args: ['--no-proxy-server', '--host-resolver-rules=' + rules + ', MAP * ~NOTFOUND, EXCLUDE 127.0.0.1', ...more] });
  let b = await start(); const phone = { ignoreHTTPSErrors: true, viewport: { width: 402, height: 874 }, deviceScaleFactor: 2, colorScheme: 'dark' };
  // the PC's screen: the QR page, photographed at an angle the way a phone sees it
  const pcs = await b.newPage({ viewport: { width: 1280, height: 720 } }); await pcs.goto('file://' + QR); await pcs.screenshot({ path: WORK + '/pc.png' });
  const cam = await b.newPage({ viewport: { width: 640, height: 480 } }); await cam.setContent(`<body style="margin:0;background:#333;overflow:hidden"><img src="data:image/png;base64,${fs.readFileSync(WORK + '/pc.png', 'base64')}" style="width:900px;margin:-30px 0 0 -20px;transform:perspective(900px) rotateY(14deg) rotate(5deg);filter:blur(.6px) brightness(.85)">`); await cam.waitForTimeout(200);
  const jpg = await cam.screenshot({ type: 'jpeg', quality: 80 }); fs.writeFileSync(WORK + '/cam.mjpeg', Buffer.concat([jpg, jpg, jpg])); fs.writeFileSync(WORK + '/cam.jpg', jpg); await b.close();
  b = await start(['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + WORK + '/cam.mjpeg']);
  const c = await b.newContext({ ...phone, permissions: ['camera'] }); c.setDefaultTimeout(8000); const p = await c.newPage(), errs = []; p.on('pageerror', (e) => errs.push(String(e)));
  await p.goto(`https://${SITE}/nq/pair.html`); check('the page fits the phone', await p.evaluate(() => [...document.querySelectorAll('main *')].every((e) => e.getBoundingClientRect().right <= innerWidth))); await p.screenshot({ path: WORK + '/pair_ask.png' });
  await p.click('#scan'); await p.waitForFunction(() => /^Live/.test(document.getElementById('say').textContent), null, { timeout: 20000 }).catch(() => {});
  const seen = await p.evaluate(() => [document.getElementById('price').textContent, document.getElementById('say').textContent, localStorage.getItem('olympus.chartlink.v1')]);
  check('the phone scans the PC\'s code with its camera: saved, connected, the live price on screen', /^2\d,\d{3}\.\d\d$/.test(seen[0]) && /^Live/.test(seen[1]) && /olympus-pc\.tail1234\.ts\.net:8444/.test(seen[2]), seen); await p.screenshot({ path: WORK + '/pair_done.png' });
  await p.click('#forget'); await p.waitForSelector('#ask:not([hidden])'); check('Disconnect: the address is gone from the phone', await p.evaluate(() => localStorage.getItem('olympus.chartlink.v1')) === null);
  await p.click('#scan'); await p.waitForTimeout(50); await p.evaluate(() => { document.getElementById('stop').click(); }); await p.setInputFiles('#photo input', WORK + '/cam.jpg'); await p.waitForSelector('#done:not([hidden])', { timeout: 8000 }).catch(() => {}); check('a photo of the code works too', await p.isVisible('#done')); await p.click('#forget');
  await p.fill('#addr', 'evil.example'); await p.click('#typed button'); check('a wrong address is refused in plain words', /not your PC/.test(await p.textContent('#say')));
  await p.goto('about:blank'); await p.goto(`https://${SITE}/nq/pair.html#pc=https%3A%2F%2F${PC}%3A8444`); await p.waitForSelector('#done:not([hidden])'); check('opened from the link: the address leaves the address bar, and the site never saw it', !/pc=/.test(p.url()) && !siteSaw.some((u) => /tail1234/.test(u)), p.url());
  // red team 12-25: a link to another PC never replaces his silently
  const kept = () => p.evaluate(() => localStorage.getItem('olympus.chartlink.v1')), other = `https://${SITE}/nq/pair.html#pc=https%3A%2F%2Fstranger.x.ts.net`;
  await p.goto('about:blank'); await p.goto(other); await p.waitForTimeout(400); const ask1 = await p.evaluate(() => (document.querySelector('section:not([hidden])') || {}).textContent || ''), f = await p.evaluate(() => (document.activeElement || {}).id);
  check('a link to another PC: asks first, names both, nothing changed, "keep" is the ready button', /olympus-pc\.tail1234\.ts\.net/.test(ask1) && /stranger\.x\.ts\.net/.test(ask1) && /olympus-pc/.test(await kept()) && f === 'keep', [ask1.replace(/\s+/g, ' '), f]); await p.screenshot({ path: WORK + '/pair_swap.png' });
  check('... it fits the phone', await p.evaluate(() => [...document.querySelectorAll('main *')].every((e) => e.getBoundingClientRect().right <= innerWidth)));
  await p.click('#keep').catch(() => {}); check('... Keep: his PC stays, connected', /olympus-pc/.test(await kept()) && await p.isVisible('#done'));
  await p.goto('about:blank'); await p.goto(other); await p.click('#swap').catch(() => {}); check('... only his tap switches', /stranger/.test(await kept()));
  await p.goto('about:blank'); await p.goto(`https://${SITE}/nq/pair.html#pc=https%3A%2F%2F${PC}%3A8444`); await p.click('#swap').catch(() => {}); await p.goto('about:blank'); await p.goto(`https://${SITE}/nq/pair.html#pc=https%3A%2F%2F${PC}%3A8444`); await p.waitForTimeout(300); check('... the same PC again: no question', await p.isVisible('#done'));
  // the chart's feed
  await p.goto(`https://${SITE}/probe.html`);
  await p.evaluate(() => { window.S = []; window.d = ChartData.create({ base: '/nq/' }); d.subscribe((s, w) => S.push([w, s.mode, s.words, s.last, s.asOf, Date.now(), s.bars.length])); d.start(); });
  await p.waitForFunction(() => S.length && S[S.length - 1][1] === 'live', null, { timeout: 15000 }).catch(() => {}); await p.waitForTimeout(8000);
  const ages = await p.evaluate(() => S.filter((x) => x[0] === 'tick').map((x) => x[5] / 1000 - x[4])); ages.sort((x, y) => x - y);
  check(`in the app: a new price about every second, ${ages.length ? ages[ages.length >> 1].toFixed(1) : '?'} s old when it lands`, ages.length >= 6 && ages[ages.length >> 1] < 2.5, ages.length);
  up = false; await p.waitForTimeout(8500); let s = await p.evaluate(() => { const x = d.state(); return [x.mode, x.words, x.bars.length]; }); check('the link drops: said at once, the picture stays', s[0] !== 'live' && /^No answer from your PC/.test(s[1]) && s[2] > 0, s);
  up = true; await p.waitForFunction(() => d.state().mode === 'live', null, { timeout: 12000 }).catch(() => {}); check('... and live again by itself', await p.evaluate(() => d.state().mode) === 'live');
  await p.evaluate(() => d.stop());
  check('the app sent the PC no cookie and no page address', pcSaw.length > 10 && pcSaw.every((x) => !x[2].cookie && !x[2].referer), pcSaw.length);
  // what else can be read from the site's page, and from another site
  const read = (u, o) => p.evaluate(([u, o]) => fetch(u, o).then((r) => r.text().then((t) => 'READ ' + r.status + ' ' + t.slice(0, 60)), (e) => 'blocked'), [u, o || {}]), pc = `https://${PC}:8444`;
  for (const u of ['/api/live/state', '/api/site/live.json', '/api/next/ticks/history', '/api/live/footprint', '/site/home.json', '/']) check(`the site's own page cannot read ${u}`, await read(pc + u) === 'blocked');
  check('... cannot post, not even to the chart route', await read(pc + '/api/chartlink/now', { method: 'POST' }) === 'blocked' && await read(pc + '/api/chartlink/now', { headers: { 'x-a': '1' } }) === 'blocked' && await read(pc + '/api/chartlink/now', { credentials: 'include' }) === 'blocked');
  await p.goto('https://evil.example/probe.html'); check('another site reads nothing', await read(pc + '/api/chartlink/now') === 'blocked' && await read(pc + '/api/chartlink/bars') === 'blocked');
  check('no page error', !errs.length, errs);
  const l = await b.newContext({ ...phone, colorScheme: 'light' }), q = await l.newPage(); await q.goto(`https://${SITE}/nq/pair.html?theme=light`); await q.evaluate(() => { try { localStorage.setItem('ren.theme', 'light'); } catch (e) { /* none */ } }); await q.reload(); await q.screenshot({ path: WORK + '/pair_light.png' });
  clearInterval(tick); await b.close(); site.closeAllConnections(); serve.closeAllConnections(); site.close(); serve.close(); process.exit(fails ? 1 : 0);
})().catch((e) => { console.log('[FAIL] g. ' + (e && e.stack || e)); process.exit(1); });
