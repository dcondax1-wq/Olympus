/* TWO PAGES, ONE MEMORY (MEMORY, 2027-01-01): what he tells either page is there in both and after closing. Before this, the page that wrote last wiped what the other had kept.
 *   node tests/test_n0101_memory_tabs.cjs        the real page, the real engine, about a minute */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), os = require('os');
const ROOT = path.join(__dirname, '../tools/web_public'), T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
let good = 0, all = 0; const ok = (n, v, more) => { all++; if (v) good++; console.log(`[${v ? 'PASS' : 'FAIL'}] ${n}${v || more === undefined ? '' : ' | ' + JSON.stringify(more).slice(0, 500)}`); };
(async () => {
  const srv = http.createServer((q, r) => { const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r); }).listen(0);
  const base = `http://127.0.0.1:${srv.address().port}`, dir = fs.mkdtempSync(path.join(os.tmpdir(), 'tabs-'));
  const phone = async () => { const c = await chromium.launchPersistentContext(dir, { viewport: { width: 402, height: 874 }, serviceWorkers: 'block', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); await c.route(/^(?:https?|wss?):\/\/(?!127\.0\.0\.1)/, (q) => q.abort()); await c.addInitScript(() => { window.requestAnimationFrame = (f) => setTimeout(() => f(performance.now()), 250); }); return c; };
  const open = async (c) => { const p = await c.newPage(); await p.goto(base + '/renaissance/more.html'); await p.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 90000, polling: 100 }); return p; };
  const say = (p, t) => p.evaluate(async (x) => String((await window.OS.say(x)).say), t), kept = (p) => p.evaluate(async () => (await window.OS.get('sync')).records.filter((x) => !x.gone && x.kind === 'memory').map((x) => x.data.text).join(' | '));
  let c = await phone(); const A = await open(c), B = await open(c), W = ['mango', 'kiwi', 'papaya', 'guava'];
  for (let i = 0; i < 4; i++) await say(i % 2 ? B : A, `remember that the ${W[i]} box number is ${i + 20}`);
  await Promise.all([say(A, 'remember that the blue door code is 5512'), say(B, 'remember that the red door code is 6613')]);
  const a = await kept(A), b = await kept(B), six = [...W, 'blue', 'red'], not = (t) => six.filter((w) => !t.includes(w));
  ok('said in turns and at the same moment: each page knows all six', !not(a).length && !not(b).length, [not(a), not(b)]);
  await say(A, 'forget the kiwi box number'); ok('forgotten on one page is forgotten on the other', !(await kept(B)).includes('kiwi'), await kept(B));
  await B.evaluate(() => new Promise((got) => { navigator.locks.request('olympus-records', () => { got(); return new Promise(() => {}); }); }));
  const t = Date.now(), r = await say(A, 'remember that the green door code is 7714'); ok('a page the phone froze does not hold the other one up for good', /remember/i.test(r) && Date.now() - t < 15000, [r, Date.now() - t]);
  await c.close(); c = await phone(); const R = await kept(await open(c)); ok('after closing everything: all there, and the forgotten one is not', !not(R + ' kiwi').length && /green/.test(R) && !/kiwi/.test(R), R);
  await c.close(); srv.close(); fs.rmSync(dir, { recursive: true, force: true }); console.log(`${good}/${all}`); process.exit(good === all ? 0 : 1);
})().catch((e) => { console.log('FAIL', String(e).slice(0, 500)); process.exit(1); });
