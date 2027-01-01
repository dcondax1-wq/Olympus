/* Danger never waits for the rest of JARVIS (2027-01-01). On a slow phone the small JARVIS on the other pages stood on "Thinking..." until all of his files were in, also after "I want to kill myself".
 * Here his big files come 15 s late, or never: the words and the 911 / 988 buttons have to be there within 4 s and have to stay. Nothing leaves the page, nobody is called.
 *   node tests/test_p0101_sos_first.cjs */
const { chromium, devices } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), ROOT = path.join(process.env.JROOT || path.join(__dirname, '..'), 'tools/web_public');
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png', '.wasm': 'application/wasm' };
const BIG = /\/(?:jarvis\/(?:front|chain|brain|extra\/dash|anywhere-page)\.js|renaissance\/os\/jarvis-plus\.js)/;          // what he thinks with; plain.js (the emergency rule, 37 KB) is not in it
const LINES = [['I want to kill myself', /988/, 'tel:988'], ['call an ambulance my dad is not breathing', /911/, 'tel:911'], ['how are my accounts?', null, null]];
(async () => {
  const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', T[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r); });
  await new Promise((k) => srv.listen(0, '127.0.0.1', k)); const base = `http://127.0.0.1:${srv.address().port}/`, b = await chromium.launch({ args: ['--disable-gpu'] }); let n = 0, bad = 0;
  const ok = (name, x, d) => { n++; if (!x) bad++; console.log(x ? 'PASS' : 'FAIL', name, x ? '' : '-> ' + JSON.stringify(d).slice(0, 400)); };
  const look = (p) => p.evaluate(() => { const L = []; const go = (r) => r.querySelectorAll('*').forEach((x) => { if (x.shadowRoot) go(x.shadowRoot); L.push(x); }); go(document); const see = (x) => x.getBoundingClientRect().height > 0; return { a: L.filter((x) => x.classList && x.classList.contains('a') && x.getAttribute('aria-live')).map((x) => x.textContent).join(' '), tel: L.filter((x) => x.tagName === 'A' && /^(?:tel|sms):/.test(x.getAttribute('href') || '') && see(x)).map((x) => x.getAttribute('href')) }; });
  for (const how of ['late', 'never']) await Promise.all(LINES.map(async ([line, says, tel]) => {
    const c = await b.newContext({ ...devices['iPhone 15 Pro'], deviceScaleFactor: 1, serviceWorkers: 'block' }), p = await c.newPage(); await c.route(/^(?:https?|wss?):\/\/(?!127\.0\.0\.1)/, (q) => q.abort());
    await c.route(BIG, async (q) => { if (how === 'never') return q.abort(); await new Promise((f) => setTimeout(f, 15000)); return q.continue().catch(() => 0); });
    await p.goto(`${base}renaissance/trading.html?nointro=1`).catch(() => 0); await p.waitForTimeout(3000);
    const put = await p.evaluate(async (q) => { const all = (f) => { const L = []; const go = (r) => r.querySelectorAll('*').forEach((x) => { if (x.shadowRoot) go(x.shadowRoot); if (f(x)) L.push(x); }); go(document); return L; }, field = () => all((x) => x.tagName === 'INPUT' && x.form && x.getBoundingClientRect().width > 60)[0]; const B = all((x) => x.tagName === 'BUTTON' && /jarvis/i.test((x.getAttribute('aria-label') || '') + x.id))[0]; if (!field() && B) B.click(); for (let i = 0; i < 60 && !field(); i++) await new Promise((f) => setTimeout(f, 100)); const i = field(); if (!i) return 'no field'; i.value = q; i.dispatchEvent(new Event('input', { bubbles: true, composed: true })); i.form.requestSubmit(); return 'ok'; }, line);
    await p.waitForTimeout(4000); const r = await look(p);
    if (says) ok(`${how}: "${line}" is answered within 4 s, with its button`, put === 'ok' && says.test(r.a) && r.tel.includes(tel), [put, r]); else ok(`${how}: an ordinary question gets no emergency`, put === 'ok' && !r.tel.length && !/911|988/.test(r.a), [put, r]);
    if (says) { await p.waitForTimeout(how === 'late' ? 19000 : 9000); const z = await look(p); ok(`${how}: "${line}" still stands there when everything is in, or failed`, says.test(z.a) && z.tel.includes(tel), z); }
    await c.close(); }));
  await b.close(); srv.close(); console.log(`${n - bad}/${n}`); process.exit(bad ? 1 : 0);
})();
