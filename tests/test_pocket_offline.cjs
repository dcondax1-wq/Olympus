/* JARVIS's engine with no signal: opened once online, the site goes away, the page and the engine still come up and know everything. node tests/test_pocket_offline.cjs */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '../tools/web_public'), T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp' };
let bad = 0, n = 0; const is = (name, ok, more) => { n++; if (!ok) bad++; console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${ok ? '' : ' | ' + JSON.stringify(more || '').slice(0, 500)}`); };
(async () => {
  let down = false; const seen = {}, srv = http.createServer((q, r) => { if (down) return q.socket.destroy(); let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; seen[u] = (seen[u] || 0) + 1; const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); r.setHeader('Cache-Control', 'no-store'); fs.createReadStream(f).pipe(r); }).listen(0);
  const base = `http://127.0.0.1:${srv.address().port}`, b = await chromium.launch(), c = await b.newContext({ viewport: { width: 402, height: 874 } }), p = await c.newPage();
  const up = () => p.waitForFunction(() => window.OS && window.OS.phone, null, { timeout: 25000 }).then(() => true, () => false);
  await p.goto(base + '/renaissance/more.html'); await p.evaluate(async () => { await navigator.serviceWorker.register('/sw.js', { scope: '/' }); await navigator.serviceWorker.ready; });
  await p.reload(); is('online: the engine starts through the site worker', await up()); await p.evaluate(() => window.OS.say('Add a task: water the plants')); await p.waitForTimeout(600);
  const wasm = () => seen['/jarvis/pocket/py/pyodide.asm.wasm']; await p.reload(); await up(); const n1 = wasm(); await p.reload(); await up(); is('Python itself is fetched once, not at every open', wasm() === n1, wasm());
  await p.waitForTimeout(500); down = true; srv.closeAllConnections(); await p.reload(); is('no signal: the engine starts from the phone', await up());
  const r = await p.evaluate(() => (window.OS ? window.OS.say('Show my tasks') : null)); is('and knows the task', /water the plants/i.test(JSON.stringify(r)), r);
  console.log(`${n - bad}/${n}`); await b.close(); srv.close(); process.exit(bad ? 1 : 0);
})().catch((e) => { console.log('FAIL', String(e).slice(0, 600)); process.exit(1); });
